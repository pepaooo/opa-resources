import unittest

import app


def fake_opa(result):
    calls = []

    def opa(decision_path, input):
        calls.append((decision_path, input))
        return result

    opa.calls = calls
    return opa


def down_opa(decision_path, input):
    raise app.OpaUnavailable("connection refused")


AUTH = {"Authorization": "Bearer abc.def.ghi"}


class InputTests(unittest.TestCase):
    def test_missing_auth_header_gives_empty_token(self):
        self.assertEqual(app.build_api_input("GET", "/invoices/42", {})["token"], "")

    def test_malformed_auth_header_gives_empty_token(self):
        self.assertEqual(app.bearer_token({"Authorization": "Basic xyz"}), "")

    def test_bearer_token_extracted(self):
        self.assertEqual(app.bearer_token(AUTH), "abc.def.ghi")

    def test_api_input_shape(self):
        self.assertEqual(
            app.build_api_input("GET", "/invoices/42", AUTH),
            {"method": "GET", "path": "/invoices/42", "token": "abc.def.ghi"},
        )

    def test_agent_input_includes_agent_header_and_approval(self):
        headers = dict(AUTH, **{"X-Agent-Id": "finance-agent"})
        got = app.build_agent_input("payments.create_transfer", headers, {"approval": {"approved_by": "bob"}})
        self.assertEqual(
            got,
            {
                "token": "abc.def.ghi",
                "agent_id": "finance-agent",
                "tool": "payments.create_transfer",
                "approval": {"approved_by": "bob"},
            },
        )

    def test_agent_input_omits_missing_approval(self):
        got = app.build_agent_input("crm.get_customer", AUTH, {})
        self.assertNotIn("approval", got)
        self.assertEqual(got["agent_id"], "")


class HandleTests(unittest.TestCase):
    def test_allowed_decision_returns_200(self):
        opa = fake_opa({"allow": True, "reasons": []})
        status, payload = app.handle("GET", "/invoices/42", AUTH, {}, opa=opa)
        self.assertEqual(status, 200)
        self.assertIn("result", payload)
        self.assertEqual(opa.calls[0][0], "demo/api/decision")

    def test_denied_decision_returns_403_with_reasons(self):
        opa = fake_opa({"allow": False, "reasons": ["b", "a"]})
        status, payload = app.handle("GET", "/invoices/42", AUTH, {}, opa=opa)
        self.assertEqual(status, 403)
        self.assertEqual(payload, {"error": "forbidden", "reasons": ["a", "b"]})

    def test_undefined_decision_is_denied(self):
        status, _ = app.handle("GET", "/invoices/42", AUTH, {}, opa=fake_opa({}))
        self.assertEqual(status, 403)

    def test_opa_unreachable_fails_closed(self):
        status, payload = app.handle("GET", "/invoices/42", AUTH, {}, opa=down_opa)
        self.assertEqual(status, 503)
        self.assertNotIn("result", payload)

    def test_agent_route_uses_agent_decision(self):
        opa = fake_opa({"allow": True, "reasons": []})
        status, _ = app.handle("POST", "/agent/tools/crm.get_customer", AUTH, {}, opa=opa)
        self.assertEqual(status, 200)
        self.assertEqual(opa.calls[0][0], "demo/agent/decision")
        self.assertEqual(opa.calls[0][1]["tool"], "crm.get_customer")

    def test_payments_route(self):
        opa = fake_opa({"allow": True, "reasons": []})
        status, _ = app.handle("POST", "/payments", AUTH, {"amount": 10}, opa=opa)
        self.assertEqual(status, 200)
        self.assertEqual(opa.calls[0][1]["path"], "/payments")

    def test_healthz(self):
        self.assertEqual(app.handle("GET", "/healthz", {}, {}, opa=down_opa)[0], 200)

    def test_unknown_route_404(self):
        self.assertEqual(app.handle("GET", "/nope", AUTH, {}, opa=fake_opa({}))[0], 404)


if __name__ == "__main__":
    unittest.main()
