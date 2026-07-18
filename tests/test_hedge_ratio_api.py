import http.client
import json
import math
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

from beta_v2.services.webserver import (
    build_hedge_ratio_payload,
    create_request_handler,
)


NOW = 1_000.0


def state_payload(**overrides: object) -> dict:
    payload = {
        "ts": NOW - 1.25,
        "beta_final": 0.8,
        "confidence": 0.81,
        "confidence_threshold": 0.65,
    }
    payload.update(overrides)
    return payload


class HedgeRatioPayloadTest(unittest.TestCase):
    def test_healthy_payload_exposes_ratio_and_normalized_allocation(self) -> None:
        payload, status = build_hedge_ratio_payload(state_payload(), generated_at=NOW)

        self.assertEqual(status, 200)
        self.assertEqual(payload["schema_version"], "1.0")
        self.assertEqual(payload["status"], "ok")
        self.assertTrue(payload["usable"])
        self.assertEqual(payload["reason_codes"], [])
        self.assertEqual(
            payload["ratio"],
            {"btc_long": 1.0, "eth_short": 0.8, "beta": 0.8},
        )
        self.assertAlmostEqual(payload["allocation"]["btc_long_weight"], 1 / 1.8)
        self.assertAlmostEqual(payload["allocation"]["eth_short_weight"], 0.8 / 1.8)
        self.assertEqual(payload["age_ms"], 1250)
        self.assertEqual(payload["max_age_ms"], 10_000)

    def test_stale_payload_is_returned_but_not_usable(self) -> None:
        payload, status = build_hedge_ratio_payload(
            state_payload(ts=NOW - 10.001), generated_at=NOW
        )

        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "stale")
        self.assertFalse(payload["usable"])
        self.assertEqual(payload["reason_codes"], ["stale"])
        self.assertEqual(payload["ratio"]["beta"], 0.8)

    def test_low_confidence_payload_is_returned_but_not_usable(self) -> None:
        payload, status = build_hedge_ratio_payload(
            state_payload(confidence=0.64), generated_at=NOW
        )

        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "low_confidence")
        self.assertFalse(payload["usable"])
        self.assertEqual(payload["reason_codes"], ["low_confidence"])

    def test_missing_state_is_unavailable(self) -> None:
        payload, status = build_hedge_ratio_payload(None, generated_at=NOW)

        self.assertEqual(status, 503)
        self.assertEqual(payload["status"], "unavailable")
        self.assertFalse(payload["usable"])
        self.assertIsNone(payload["ratio"]["beta"])
        self.assertIsNone(payload["allocation"]["btc_long_weight"])

    def test_non_finite_or_non_positive_beta_is_unavailable(self) -> None:
        for beta in (math.nan, math.inf, 0, -0.1, "not-a-number"):
            with self.subTest(beta=beta):
                payload, status = build_hedge_ratio_payload(
                    state_payload(beta_final=beta), generated_at=NOW
                )
                self.assertEqual(status, 503)
                self.assertIn("beta_unavailable", payload["reason_codes"])

    def test_schema_keys_remain_stable_when_unavailable(self) -> None:
        healthy, _ = build_hedge_ratio_payload(state_payload(), generated_at=NOW)
        unavailable, _ = build_hedge_ratio_payload(None, generated_at=NOW)

        self.assertEqual(healthy.keys(), unavailable.keys())
        self.assertEqual(healthy["ratio"].keys(), unavailable["ratio"].keys())
        self.assertEqual(healthy["allocation"].keys(), unavailable["allocation"].keys())


class HedgeRatioHttpTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        html_path = Path(self._temp_dir.name) / "index.html"
        html_path.write_text("dashboard", encoding="utf-8")
        self.state = {"payload": state_payload(), "last_api_log": 0.0}
        handler = create_request_handler(
            html_path,
            self.state,
            threading.Lock(),
            False,
            time_fn=lambda: NOW,
        )
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self._temp_dir.cleanup()

    def request(self, path: str) -> tuple[http.client.HTTPResponse, bytes]:
        connection = http.client.HTTPConnection(*self.server.server_address, timeout=2)
        connection.request("GET", path)
        response = connection.getresponse()
        body = response.read()
        connection.close()
        return response, body

    def test_versioned_endpoint_has_json_and_no_store_headers(self) -> None:
        response, body = self.request("/api/v1/hedge-ratio?ignored=true")
        payload = json.loads(body)

        self.assertEqual(response.status, 200)
        self.assertEqual(response.getheader("Cache-Control"), "no-store")
        self.assertEqual(
            response.getheader("Content-Type"), "application/json; charset=utf-8"
        )
        self.assertEqual(payload["status"], "ok")

    def test_unavailable_endpoint_returns_machine_readable_503(self) -> None:
        self.state["payload"] = None
        response, body = self.request("/api/v1/hedge-ratio")
        payload = json.loads(body)

        self.assertEqual(response.status, 503)
        self.assertEqual(response.getheader("Cache-Control"), "no-store")
        self.assertEqual(payload["status"], "unavailable")

    def test_existing_state_endpoint_remains_available(self) -> None:
        response, body = self.request("/api/state")

        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(body)["beta_final"], 0.8)


if __name__ == "__main__":
    unittest.main()
