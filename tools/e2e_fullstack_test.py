#!/usr/bin/env python3
"""Real cross-repo full-stack E2E verification for Tiangong-Xianzhen.

Compiles and runs real Go binaries for:
  1. server-battle (standalone 20Hz co-op factory/TD battle server)
  2. server-platform/go/tg_lobby (isolated platform lobby & fair monetization service)
And executes end-to-end HTTP + CORS + RFC 6455 WebSocket co-op gameplay, reconnect,
fair-play 0-P2W validation, full-map skin sets, host-shared DLCs, multi-volume permanent
pass shelf, ad-free skip + 1-match skin trial, and signed settlement.
Uses Python standard library only (zero pip dependencies).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import socket
import struct
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def http_req(method: str, url: str, body: dict | None = None, extra_headers: dict | None = None) -> tuple[int, dict, dict]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = resp.read().decode("utf-8")
            parsed = json.loads(raw) if raw.strip() else {}
            return resp.status, dict(resp.headers), parsed
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        parsed = json.loads(raw) if raw.strip() else {}
        return e.code, dict(e.headers), parsed


class SimpleWSClient:
    """Minimal stdlib RFC 6455 WebSocket client for E2E verification."""

    def __init__(self, ws_url: str) -> None:
        parsed = urllib.parse.urlparse(ws_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        path = parsed.path + (f"?{parsed.query}" if parsed.query else "")
        self.sock = socket.create_connection((host, port), timeout=5)
        key = base64.b64encode(secrets.token_bytes(16)).decode("ascii")
        handshake = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(handshake.encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("WS handshake closed early")
            buf += chunk
        header_bytes, self._extra = buf.split(b"\r\n\r\n", 1)
        if b"101" not in header_bytes.splitlines()[0]:
            raise RuntimeError(f"WS upgrade failed: {header_bytes!r}")

    def _recv_exact(self, n: int) -> bytes:
        out = bytearray()
        if self._extra:
            take = min(n, len(self._extra))
            out.extend(self._extra[:take])
            self._extra = self._extra[take:]
        while len(out) < n:
            chunk = self.sock.recv(n - len(out))
            if not chunk:
                raise RuntimeError("WS EOF")
            out.extend(chunk)
        return bytes(out)

    def send_json(self, obj: dict) -> None:
        payload = json.dumps(obj).encode("utf-8")
        mask = secrets.token_bytes(4)
        header = bytearray([0x81])
        ln = len(payload)
        if ln < 126:
            header.append(0x80 | ln)
        elif ln <= 65535:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", ln))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", ln))
        header.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def recv_json(self) -> dict:
        while True:
            b1, b2 = self._recv_exact(2)
            opcode = b1 & 0x0F
            ln = b2 & 0x7F
            if ln == 126:
                ln = struct.unpack("!H", self._recv_exact(2))[0]
            elif ln == 127:
                ln = struct.unpack("!Q", self._recv_exact(8))[0]
            payload = self._recv_exact(ln)
            if opcode == 1:
                return json.loads(payload.decode("utf-8"))
            if opcode == 8:
                raise RuntimeError("WS closed by server")

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


def wait_health(url: str) -> None:
    deadline = time.time() + 10
    while time.time() < deadline:
        try:
            code, _, data = http_req("GET", url)
            if code == 200 and data.get("ok"):
                return
        except Exception:
            pass
        time.sleep(0.1)
    raise RuntimeError(f"Service did not become healthy: {url}")


def main() -> None:
    battle_port = free_port()
    lobby_port = free_port()
    secret = "e2e-verified-shared-secret"
    battle_http = f"http://127.0.0.1:{battle_port}"
    battle_ws = f"ws://127.0.0.1:{battle_port}"
    lobby_http = f"http://127.0.0.1:{lobby_port}"

    with tempfile.TemporaryDirectory(prefix="tg_e2e_", ignore_cleanup_errors=True) as tmp:
        battle_bin = Path(tmp) / ("tg-battle.exe" if os.name == "nt" else "tg-battle")
        lobby_bin = Path(tmp) / ("tg-lobby.exe" if os.name == "nt" else "tg-lobby")

        subprocess.run(
            ["go", "build", "-o", str(battle_bin), "./cmd/battle-server"],
            cwd=ROOT / "server-battle",
            check=True,
        )
        subprocess.run(
            ["go", "build", "-o", str(lobby_bin), "./cmd/tg-lobby"],
            cwd=ROOT / "server-platform" / "go" / "tg_lobby",
            check=True,
        )

        state_file = Path(tmp) / "tg_lobby_state.json"
        env = os.environ.copy()
        env.update({
            "TG_ENV": "production",
            "TG_SHARED_SECRET": secret + "-prod-grade-hmac-secret-2026",
            "TG_STATE_FILE": str(state_file),
            "TG_BATTLE_ADDR": f"127.0.0.1:{battle_port}",
            "TG_LOBBY_ADDR": f"127.0.0.1:{lobby_port}",
            "TG_BATTLE_HTTP_URL": battle_http,
            "TG_BATTLE_WS_URL": battle_ws,
            "TG_LOBBY_PUBLIC_URL": lobby_http,
        })

        p_battle = subprocess.Popen([str(battle_bin)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        p_lobby = subprocess.Popen([str(lobby_bin)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

        try:
            wait_health(f"{battle_http}/healthz")
            wait_health(f"{lobby_http}/healthz")

            # 1. Verify CORS preflight on both servers + unsigned internal endpoints rejected (401)
            for url in (f"{lobby_http}/api/v1/auth/login", f"{battle_http}/internal/rooms"):
                code, hdrs, _ = http_req("OPTIONS", url)
                assert code == 204 and hdrs.get("Access-Control-Allow-Origin") == "*"

            u_room_code, _, _ = http_req("POST", f"{battle_http}/internal/rooms", {"room_id": "forged"})
            assert u_room_code == 401, f"expected 401 on unsigned /internal/rooms, got {u_room_code}"
            u_settle_code, _, _ = http_req("POST", f"{lobby_http}/api/v1/match/settle", {"room_id": "forged", "combat_bonus": 0})
            assert u_settle_code == 401, f"expected 401 on unsigned /api/v1/match/settle, got {u_settle_code}"

            # 2. Verify FairPlay Redlines + Zero-P2W Store Catalog across tiers
            code, _, pol = http_req("GET", f"{lobby_http}/api/v1/policy/fairplay")
            assert code == 200 and pol["stamina_gate"] is False and pol["pay_to_win"] is False
            assert pol["gacha_enabled"] is False and pol["pass_expires"] is False and pol["max_combat_bonus_allowed"] == 0

            for tier in ("pc_console", "minigame_web", "all"):
                code, _, cat = http_req("GET", f"{lobby_http}/api/v1/store/catalog?platform_tier={tier}")
                assert code == 200 and cat["fairplay_verified"] is True and len(cat["items"]) >= 11
                for it in cat["items"]:
                    assert it["combat_bonus"] == 0 and it["is_gacha"] is False and it["expires"] is False

            # 3. Multi-channel Login (PC Steam + WeChat MiniGame) + Receipt HMAC helper in TG_ENV=production
            full_secret = (secret + "-prod-grade-hmac-secret-2026").encode("utf-8")

            def sign_receipt(channel: str, player_id: str, target_id: str, amount_cents: int, receipt_id: str) -> str:
                msg = f"{channel.lower().strip() or 'dev'}|{player_id}|{target_id}|{amount_cents}|{receipt_id}".encode("utf-8")
                return hmac.new(full_secret, msg, hashlib.sha256).hexdigest()

            _, _, full_cat = http_req("GET", f"{lobby_http}/api/v1/store/catalog?platform_tier=all")
            sku_prices = {it["sku_id"]: it["price_cents"] for it in full_cat["items"]}

            _, _, p1 = http_req("POST", f"{lobby_http}/api/v1/auth/login", {
                "channel": "steam", "platform_tier": "pc_console", "external_user_id": "steam_e2e_1", "nickname": "太极宗师",
            })
            _, _, p2 = http_req("POST", f"{lobby_http}/api/v1/auth/login", {
                "channel": "wechat_mini", "platform_tier": "minigame_web", "external_user_id": "wx_e2e_2", "nickname": "招财小仙",
            })
            assert p1["ok"] and p2["ok"]

            # Strict production receipt check: unsigned purchase must fail with 401
            unauth_buy_code, _, _ = http_req("POST", f"{lobby_http}/api/v1/store/purchase", {
                "player_id": p1["player_id"], "sku_id": "map_skin_spring_wealth_set",
            })
            assert unauth_buy_code == 401, f"expected 401 on unsigned IAP in production mode, got {unauth_buy_code}"

            # Audit endpoint must also reject unsigned calls with 401
            unauth_aud_code, _, _ = http_req("GET", f"{lobby_http}/api/v1/payment/audit?player_id={p1['player_id']}")
            assert unauth_aud_code == 401, f"expected 401 on unsigned payment audit, got {unauth_aud_code}"

            # 4. Versioned Cloud Save + 409 Stale Revision Guard
            code, _, cs1 = http_req("POST", f"{lobby_http}/api/v1/cloudsave/put", {
                "player_id": p1["player_id"], "expected_revision": 0, "payload_json": "{\"saved_bp\":3}",
            })
            assert code == 200 and cs1["revision"] == 1
            code, _, _ = http_req("POST", f"{lobby_http}/api/v1/cloudsave/put", {
                "player_id": p1["player_id"], "expected_revision": 0, "payload_json": "{\"stale\":1}",
            })
            assert code == 409

            # 5. Flagship Full-Map Skin Set + Host-Shared DLC + 4-Pack + Friend Gift + Minigame Ad-Free Card Skip & Trial
            def buy_signed(player: dict, channel: str, sku_id: str, receipt_id: str, gift_to: str = "") -> dict:
                price = sku_prices[sku_id]
                body = {
                    "player_id": player["player_id"],
                    "sku_id": sku_id,
                    "channel": channel,
                    "receipt_id": receipt_id,
                    "receipt_sig": sign_receipt(channel, player["player_id"], sku_id, price, receipt_id),
                }
                if gift_to:
                    body["gift_to_player_id"] = gift_to
                code, _, resp = http_req("POST", f"{lobby_http}/api/v1/store/purchase", body)
                assert code == 200 and resp.get("ok"), f"signed purchase {sku_id} failed: code={code} resp={resp}"
                return resp

            buy_map = buy_signed(p1, "steam", "map_skin_spring_wealth_set", "e2e_rcpt_map")
            assert buy_map["ok"] and buy_map["equipped_map_skin_id"] == "map_skin_spring_wealth_set" and buy_map["combat_bonus"] == 0

            buy_dlc = buy_signed(p1, "steam", "dlc_spring_jade_realm", "e2e_rcpt_dlc")
            assert buy_dlc["ok"] and buy_dlc["combat_bonus"] == 0

            buy_theme = buy_signed(p1, "steam", "theme_spring_wealth_hall", "e2e_rcpt_theme")
            assert buy_theme["ok"] and buy_theme["combat_bonus"] == 0

            gift = buy_signed(p1, "steam", "emote_spring_wealth_pack", "e2e_rcpt_gift", gift_to=p2["player_id"])
            assert gift["ok"] and gift.get("gift_id") and "emote_spring_wealth_pack" in gift["owned_skus"]

            # Revenue V2: Light Card 90d (zero daily chore), Choose-One Offer, Cosmetic Trial, Safe Gift & No-License Minigame Compliance
            lc_buy = buy_signed(p1, "steam", "light_card_90d", "e2e_rcpt_lc90")
            assert lc_buy["ok"] and lc_buy["light_card_active"] is True and lc_buy["combat_bonus"] == 0
            _, _, lc_st = http_req("GET", f"{lobby_http}/api/v1/lightcard/status?player_id={p1['player_id']}")
            assert lc_st["ok"] and lc_st["active"] is True and lc_st["daily_login_chore"] is False and lc_st["max_total_loadout_slots"] >= 12

            _, _, offers = http_req("GET", f"{lobby_http}/api/v1/store/offers?player_id={p1['player_id']}")
            assert offers["ok"] and offers["iap_enabled"] is True and len(offers["offers"]) == 2
            choose_offer = next(o for o in offers["offers"] if o["offer_id"] == "fest_spring_choose_one")
            _, _, choose_buy = http_req("POST", f"{lobby_http}/api/v1/store/buy_offer", {
                "player_id": p1["player_id"], "offer_id": "fest_spring_choose_one",
                "chosen_sku_id": "card_bg_spring_gold", "expected_price_cents": choose_offer["price_cents"],
                "channel": "steam", "receipt_id": "e2e_rcpt_choose1",
                "receipt_sig": sign_receipt("steam", p1["player_id"], "fest_spring_choose_one", choose_offer["price_cents"], "e2e_rcpt_choose1"),
            })
            assert choose_buy["ok"] and choose_buy["granted_skus"] == ["card_bg_spring_gold"] and choose_buy["combat_bonus"] == 0

            _, _, trial_res = http_req("POST", f"{lobby_http}/api/v1/cosmetics/trial", {
                "player_id": p2["player_id"], "sku_id": "map_skin_qingcheng_jade_set",
            })
            assert trial_res["ok"] and trial_res["permanent_granted"] is False and trial_res["combat_bonus"] == 0

            _, _, p_nolic = http_req("POST", f"{lobby_http}/api/v1/auth/login", {
                "channel": "wechat_mini", "platform_tier": "minigame_iaa_only", "external_user_id": "wx_nolic_e2e", "nickname": "纯IAA道友",
            })
            nolic_buy_code, _, _ = http_req("POST", f"{lobby_http}/api/v1/store/purchase", {
                "player_id": p_nolic["player_id"], "sku_id": "skin_caishen_qdao",
                "channel": "wechat_mini", "receipt_id": "e2e_rcpt_nolic",
                "receipt_sig": sign_receipt("wechat_mini", p_nolic["player_id"], "skin_caishen_qdao", sku_prices["skin_caishen_qdao"], "e2e_rcpt_nolic"),
            })
            assert nolic_buy_code == 403, f"expected 403 IAP block on minigame_iaa_only, got {nolic_buy_code}"
            _, _, nolic_ad = http_req("POST", f"{lobby_http}/api/v1/ads/rewarded", {
                "player_id": p_nolic["player_id"], "placement_id": "trial_showcase_1match",
            })
            assert nolic_ad["ok"] and nolic_ad["weekly_cap"] == 7 and nolic_ad["combat_bonus"] == 0

            card = buy_signed(p2, "wechat_mini", "ad_free_forever_card", "e2e_rcpt_adfree")
            assert card["ok"] and card["owns_ad_free_card"] is True
            _, _, ad = http_req("POST", f"{lobby_http}/api/v1/ads/rewarded", {
                "player_id": p2["player_id"], "placement_id": "encounter_extra_reroll",
            })
            assert ad["ok"] and ad["ad_skipped_via_card"] is True and ad["granted_extra_reroll"] is True and ad["combat_bonus"] == 0

            # 6. Co-op 6-char Party Create (host DLC map), Join, Verify Shared Full-Map Skin + Shared DLC + Start Battle
            _, _, party = http_req("POST", f"{lobby_http}/api/v1/party/create", {
                "player_id": p1["player_id"], "mode": "standard", "map_id": "jade_spring_realm", "max_waves": 3, "affixes": ["rich_veins"],
            })
            room_code = party["room_code"]
            _, _, joined = http_req("POST", f"{lobby_http}/api/v1/party/join", {
                "player_id": p2["player_id"], "room_code": room_code,
            })
            assert joined["shared_theme_id"] == "theme_spring_wealth_hall"
            assert joined["shared_map_skin_id"] == "map_skin_spring_wealth_set"
            assert "dlc_spring_jade_realm" in joined["shared_dlc_ids"]
            assert joined["shared_theme_combat_bonus"] == 0

            _, _, start1 = http_req("POST", f"{lobby_http}/api/v1/party/start", {
                "player_id": p1["player_id"], "room_code": room_code, "map_id": "jade_spring_realm",
            })
            assert start1["ok"] and start1["join_ticket"]
            _, _, ticket2_resp = http_req("POST", f"{lobby_http}/api/v1/party/reconnect", {
                "player_id": p2["player_id"], "room_code": room_code,
            })

            # 7. Real Co-op WebSocket Session verifying map_id, shared_map_skin_id, build, reconnect & settlement
            ws1 = SimpleWSClient(f"{start1['battle_ws_url']}?ticket={urllib.parse.quote(start1['join_ticket'])}")
            ws2 = SimpleWSClient(f"{ticket2_resp['battle_ws_url']}?ticket={urllib.parse.quote(ticket2_resp['join_ticket'])}")
            try:
                snap1 = ws1.recv_json()
                assert snap1["type"] == "snapshot" and snap1["combat_bonus"] == 0
                assert snap1["map_id"] == "jade_spring_realm"
                assert snap1["shared_map_skin_id"] == "map_skin_spring_wealth_set"
                assert snap1.get("next_wave_preview"), "expected next_wave_preview during prep"
                _ = ws2.recv_json()

                ws1.send_json({"type": "ping", "client_ms": 987654321})
                got_pong = False
                for _ in range(10):
                    msg = ws1.recv_json()
                    if msg.get("type") == "pong" and msg.get("echo_client_ms") == 987654321:
                        got_pong = True
                        break
                assert got_pong

                ws1.send_json({"type": "auto_route_conveyor", "tile_x": 10, "tile_y": 12, "end_tile_x": 13, "end_tile_y": 12})
                ws1.send_json({"type": "place_block", "block_type": "regen-projector", "tile_x": 15, "tile_y": 11})
                ws1.send_json({"type": "place_block", "block_type": "force-projector", "tile_x": 17, "tile_y": 11})
                ws1.send_json({"type": "cast_skill", "skill_id": "skill_pozhen_leizhen", "x": 16, "y": 12})
                ws2.send_json({"type": "deploy_blueprint", "blueprint_id": "twin_duo_bunker", "tile_x": 13, "tile_y": 12})
                ws2.send_json({"type": "cast_firework"})
                ws2.send_json({"type": "send_emote", "emote_id": "emote_gongxi_facai"})

                # Confirm server processed ws2's firework before simulating disconnect
                for _ in range(10):
                    ack = ws2.recv_json()
                    if ack.get("last_firework_by") == "招财小仙":
                        break

                # Reconnect P2 mid-match
                ws2.close()
                time.sleep(0.1)
                _, _, reconn2 = http_req("POST", f"{lobby_http}/api/v1/party/reconnect", {
                    "player_id": p2["player_id"], "room_code": room_code,
                })
                ws2 = SimpleWSClient(f"{reconn2['battle_ws_url']}?ticket={urllib.parse.quote(reconn2['join_ticket'])}")
                resync = ws2.recv_json()
                block_types = {b["block_type"] for b in resync.get("buildings", [])}
                assert "regen-projector" in block_types and "force-projector" in block_types
                assert resync.get("weekly_affix_id", 0) in (1, 2, 3, 4, 5)
                assert resync.get("last_firework_by") == "招财小仙"
                assert "RESONANCE" in resync.get("last_skill_event", "")
                assert resync.get("ai_persona") in ("raider", "siege", "breaker") and resync.get("ai_intent_hint")

                ws1.send_json({"type": "start_wave"})
                time.sleep(0.15)
                ws1.send_json({"type": "finish_extract"})
            finally:
                ws1.close()
                ws2.close()

            # 8. Settlement -> Vol1 Pass Claim -> Switch to Vol2 Permanent Shelf (zero XP reset!)
            settled_ok = False
            pass_status = {}
            for _ in range(30):
                _, _, pass_status = http_req("GET", f"{lobby_http}/api/v1/pass/status?player_id={p1['player_id']}")
                if pass_status.get("current_xp", 0) >= 50:
                    settled_ok = True
                    break
                time.sleep(0.1)
            assert settled_ok and pass_status["expires"] is False

            _, _, claim = http_req("POST", f"{lobby_http}/api/v1/pass/claim", {
                "player_id": p1["player_id"], "volume_id": "vol1_spring_fortune", "tier": 1,
            })
            assert claim["ok"] and claim["expires"] is False

            # Dual-track play-first-buy-later: unowned premium track blocked (403) -> unlock pass -> claim all unlocked premium rewards
            prem_denied_code, _, _ = http_req("POST", f"{lobby_http}/api/v1/pass/claim", {
                "player_id": p1["player_id"], "volume_id": "vol1_spring_fortune", "tier": 0, "track": "premium",
            })
            assert prem_denied_code == 403, f"expected 403 for unowned pass premium claim, got {prem_denied_code}"
            pass_buy = buy_signed(p1, "steam", "pass_spirit_journey_permanent", "e2e_rcpt_pass_v1")
            assert pass_buy["ok"]
            _, _, prem_claim = http_req("POST", f"{lobby_http}/api/v1/pass/claim", {
                "player_id": p1["player_id"], "volume_id": "vol1_spring_fortune", "tier": 0, "track": "premium",
            })
            assert prem_claim["ok"] and prem_claim["owned"] is True and prem_claim["claimed_count"] >= 1 and prem_claim["expires"] is False

            _, _, act_v2 = http_req("POST", f"{lobby_http}/api/v1/pass/activate", {
                "player_id": p1["player_id"], "volume_id": "vol2_qingcheng_artisan",
            })
            assert act_v2["ok"] and act_v2["active_pass_volume_id"] == "vol2_qingcheng_artisan" and act_v2["expires"] is False

            _, _, vols = http_req("GET", f"{lobby_http}/api/v1/pass/volumes?player_id={p1['player_id']}")
            assert vols["ok"] and vols["any_volume_expires"] is False and len(vols["volumes"]) == 4
            assert vols["volumes"][0]["current_xp"] >= 50

            # 9. Verify Xuanming-inspired systems end-to-end:
            #    a) Weekly Wuxing + 10-Season Cycle + 4-Week Rollover Pool + Free 7-Slot Loadouts
            _, _, rot = http_req("GET", f"{lobby_http}/api/v1/rotation/status?player_id={p1['player_id']}")
            assert rot["ok"] and rot["weekly_affix"]["id"] in (1, 2, 3, 4, 5) and len(rot["honors"]) == 10
            assert rot["season_points"] >= 1 and rot["rollover_pool"]["pool_cap"] >= 400

            _, _, ld = http_req("GET", f"{lobby_http}/api/v1/loadout/list?player_id={p1['player_id']}")
            assert ld["ok"] and ld["max_free_slots"] == 7 and len(ld["free_skills"]) == 5 and len(ld["free_seals"]) == 5

            #    b) Steam-style 8.5x Complete-the-Set Series Bundle (deducts already-owned items!)
            _, _, sq = http_req("GET", f"{lobby_http}/api/v1/store/series_bundle?player_id={p1['player_id']}&series_id=spring_wealth_series")
            assert sq["ok"] and sq["discount_bps"] == 8500 and len(sq["missing_skus"]) > 0 and sq["combat_bonus"] == 0
            _, _, sb = http_req("POST", f"{lobby_http}/api/v1/store/buy_series_bundle", {
                "player_id": p1["player_id"], "series_id": "spring_wealth_series", "expected_price_cents": sq["discount_price_cents"],
                "channel": "steam", "receipt_id": "e2e_rcpt_series1",
                "receipt_sig": sign_receipt("steam", p1["player_id"], "spring_wealth_series", sq["discount_price_cents"], "e2e_rcpt_series1"),
            })
            assert sb["ok"] and sb["combat_bonus"] == 0

            #    c) Atomic Unsplittable 2P Party Backfill -> Exact 5P Wuxing Real Matchmaking on Battle Server
            _, _, p3 = http_req("POST", f"{lobby_http}/api/v1/auth/login", {"channel": "taptap", "external_user_id": "xm_e2e_3", "nickname": "道友丙"})
            _, _, p4 = http_req("POST", f"{lobby_http}/api/v1/auth/login", {"channel": "poki", "external_user_id": "xm_e2e_4", "nickname": "道友丁"})
            _, _, p5 = http_req("POST", f"{lobby_http}/api/v1/auth/login", {"channel": "discord_activity", "external_user_id": "xm_e2e_5", "nickname": "道友戊"})
            _, _, duo_party = http_req("POST", f"{lobby_http}/api/v1/party/create", {"player_id": p1["player_id"]})
            http_req("POST", f"{lobby_http}/api/v1/party/join", {"player_id": p2["player_id"], "room_code": duo_party["room_code"]})
            _, _, q1 = http_req("POST", f"{lobby_http}/api/v1/match/enqueue", {"player_id": p1["player_id"], "room_code": duo_party["room_code"], "target_team_size": 5})
            assert q1["ticket"]["state"] == "queued"
            http_req("POST", f"{lobby_http}/api/v1/match/enqueue", {"player_id": p3["player_id"], "target_team_size": 5})
            http_req("POST", f"{lobby_http}/api/v1/match/enqueue", {"player_id": p4["player_id"], "target_team_size": 5})
            _, _, q5 = http_req("POST", f"{lobby_http}/api/v1/match/enqueue", {"player_id": p5["player_id"], "target_team_size": 5})
            assert q5["ticket"]["state"] == "matched" and q5["ticket"]["join_ticket"]
            _, _, st_p1 = http_req("GET", f"{lobby_http}/api/v1/match/status?player_id={p1['player_id']}")
            _, _, st_p2 = http_req("GET", f"{lobby_http}/api/v1/match/status?player_id={p2['player_id']}")
            assert st_p1["ticket"]["room_id"] == q5["ticket"]["room_id"] == st_p2["ticket"]["room_id"]

            #    d) Celebration Firework Weekly Soft Cap + Direct Spirit Jade Cosmetic Unlock (0-P2W)
            _, _, fw = http_req("POST", f"{lobby_http}/api/v1/social/firework_claim", {"player_id": p2["player_id"]})
            assert fw["ok"] and fw["weekly_cap"] == 300 and fw["combat_bonus"] == 0
            jade_item = next((it for it in full_cat["items"] if 0 < it.get("spirit_jade_price", 0) <= 60), None)
            if jade_item:
                j_code, _, j_buy = http_req("POST", f"{lobby_http}/api/v1/store/purchase", {
                    "player_id": p2["player_id"], "sku_id": jade_item["sku_id"], "payment_method": "spirit_jade",
                })
                assert j_code == 200 and j_buy["ok"] and j_buy["combat_bonus"] == 0

            # Verify signed payment audit query returns records
            aud_sig = hmac.new(full_secret, p1["player_id"].encode("utf-8"), hashlib.sha256).hexdigest()
            aud_code, _, aud_list = http_req("GET", f"{lobby_http}/api/v1/payment/audit?player_id={p1['player_id']}", extra_headers={"X-TG-Signature": aud_sig})
            assert aud_code == 200 and aud_list["ok"] and len(aud_list["records"]) >= 5

            #    e) Differentiator Core: Tactical Puzzle Workshop (#TGZ:) + Self-Imposed Trial Vows (#TGV:)
            _, _, pz_list = http_req("GET", f"{lobby_http}/api/v1/puzzle/list?player_id={p1['player_id']}&tab=hot")
            assert pz_list["ok"] and len(pz_list["puzzles"]) >= 3 and pz_list["combat_bonus"] == 0
            _, _, pz_draft = http_req("POST", f"{lobby_http}/api/v1/puzzle/draft", {
                "player_id": p1["player_id"], "title": "双弩卡口极简残局", "hint": "先卡口再补墙",
                "spec": {"copper_budget": 110, "lead_budget": 40, "wave_count": 1, "core_hp_pct": 80, "enemy_count": 4, "vow_mask": 1},
            })
            assert pz_draft["ok"] and pz_draft["puzzle"]["state"] == "draft"
            _, _, pz_pub = http_req("POST", f"{lobby_http}/api/v1/puzzle/verify_publish", {
                "player_id": p1["player_id"], "puzzle_id": pz_draft["puzzle"]["puzzle_id"],
                "spec_revision": 1, "victory": True, "copper_spent": 88,
            })
            assert pz_pub["ok"] and pz_pub["puzzle"]["state"] == "published" and pz_pub["share_code"].startswith("#TGZ:")
            _, _, pz_clr = http_req("POST", f"{lobby_http}/api/v1/puzzle/clear", {
                "player_id": p2["player_id"], "puzzle_id": pz_draft["puzzle"]["puzzle_id"], "victory": True, "copper_spent": 72,
            })
            assert pz_clr["ok"] and pz_clr["new_server_record"] is True and pz_clr["granted_jade"] == 0 and pz_clr["combat_bonus"] == 0
            _, _, pz_like = http_req("POST", f"{lobby_http}/api/v1/puzzle/like", {
                "player_id": p2["player_id"], "puzzle_id": pz_draft["puzzle"]["puzzle_id"],
            })
            assert pz_like["ok"] and pz_like["like_count"] == 1

            _, _, vow_rec = http_req("POST", f"{lobby_http}/api/v1/vow/record", {
                "player_id": p1["player_id"], "map_id": "jade_spring_realm", "vow_mask": 7,
                "victory": True, "waves_cleared": 5, "copper_spent": 140,
            })
            assert vow_rec["ok"] and vow_rec["granted_jade"] == 0 and vow_rec["combat_bonus"] == 0
            assert vow_rec["card"]["share_code"].startswith("#TGV:") and vow_rec["card"]["vow_count"] == 3

            # 10. Real process restart persistence test for tg-lobby (TG_STATE_FILE)
            p_lobby.terminate()
            p_lobby.wait(timeout=5)
            p_lobby = subprocess.Popen([str(lobby_bin)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            wait_health(f"{lobby_http}/healthz")

            _, _, h_after = http_req("GET", f"{lobby_http}/healthz")
            assert h_after.get("persistence_enabled") is True
            _, _, p1_after = http_req("POST", f"{lobby_http}/api/v1/auth/login", {
                "channel": "steam", "platform_tier": "pc_console", "external_user_id": "steam_e2e_1", "nickname": "太极宗师",
            })
            _, _, p2_after = http_req("POST", f"{lobby_http}/api/v1/auth/login", {
                "channel": "wechat_mini", "platform_tier": "minigame_web", "external_user_id": "wx_e2e_2", "nickname": "招财小仙",
            })
            assert p1_after["player_id"] == p1["player_id"] and p1_after["active_pass_volume_id"] == "vol2_qingcheng_artisan"
            assert p2_after["player_id"] == p2["player_id"] and p2_after["owns_ad_free_card"] is True
            _, _, cs_after = http_req("GET", f"{lobby_http}/api/v1/cloudsave/get?player_id={p1['player_id']}")
            assert cs_after["ok"] and cs_after["revision"] == 1
            _, _, vols_after = http_req("GET", f"{lobby_http}/api/v1/pass/volumes?player_id={p1['player_id']}")
            assert vols_after["volumes"][0]["current_xp"] == vols["volumes"][0]["current_xp"]
            assert p1_after["light_card_active"] is True

            # Verify persisted GiftOrder, VowCard & Payment Webhook Refund survive restart
            wh_payload = {"event_type": "chargeback", "channel": "steam", "receipt_id": "e2e_rcpt_gift", "reason": "e2e_webhook_verify"}
            wh_bytes = json.dumps(wh_payload).encode("utf-8")
            full_secret = (secret + "-prod-grade-hmac-secret-2026").encode("utf-8")
            wh_sig = hmac.new(full_secret, wh_bytes, hashlib.sha256).hexdigest()
            unauth_wh, _, _ = http_req("POST", f"{lobby_http}/api/v1/payment/webhook", wh_payload)
            assert unauth_wh == 401
            wh_code, _, wh_resp = http_req("POST", f"{lobby_http}/api/v1/payment/webhook", wh_payload, {"X-TG-Signature": wh_sig})
            assert wh_code == 200 and wh_resp["ok"] is True and wh_resp["status"] == "refunded" and "emote_spring_wealth_pack" in wh_resp["revoked_skus"]

            _, _, vow_card_after = http_req("GET", f"{lobby_http}/api/v1/vow/card?card_id={vow_rec['card']['card_id']}")
            assert vow_card_after["ok"] and vow_card_after["card"]["share_code"] == vow_rec["card"]["share_code"]

            _, _, sb_list = http_req("GET", f"{lobby_http}/api/v1/store/series_bundles?player_id={p1['player_id']}")
            assert sb_list["ok"] and len(sb_list["series"]) == 2

            print(json.dumps({
                "e2e_status": "ALL_PASSED",
                "production_env_hmac_auth_verified": True,
                "cors_verified": True,
                "fairplay_zero_p2w_verified": True,
                "cloudsave_conflict_409_verified": True,
                "full_map_skin_shared_verified": True,
                "host_shared_dlc_map_verified": True,
                "ad_free_card_skip_and_reroll_verified": True,
                "ws_coop_skills_resonance_firework_reconnect_verified": True,
                "multi_volume_permanent_pass_4vols_dual_track_verified": True,
                "revenue_v2_light_card_choose_one_trial_gift_revoke_nolic_verified": True,
                "payment_webhook_chargeback_autorevoke_verified": True,
                "puzzle_workshop_and_trial_vows_share_cards_verified": True,
                "xuanming_weekly_wuxing_and_10season_cycle_verified": True,
                "xuanming_4week_rollover_pool_verified": True,
                "xuanming_atomic_party_backfill_5p_wuxing_verified": True,
                "xuanming_85pct_series_bundle_verified": True,
                "real_process_restart_persistence_verified": True,
                "weekly_affix": rot["weekly_affix"]["name"],
                "active_season": rot["season"]["theme"]["name"],
                "vol1_preserved_xp": vols["volumes"][0]["current_xp"],
            }, indent=2, ensure_ascii=False))
        finally:
            p_battle.terminate()
            p_lobby.terminate()
            try:
                p_battle.wait(timeout=5)
            except Exception:
                p_battle.kill()
            try:
                p_lobby.wait(timeout=5)
            except Exception:
                p_lobby.kill()
            for proc in (p_battle, p_lobby):
                if proc.stdout:
                    proc.stdout.close()


if __name__ == "__main__":
    main()
