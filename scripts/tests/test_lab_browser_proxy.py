"""The lab browser never goes out directly (KAN-114): every website goes through the proxy, and without it the browser
refuses pages. Reads the files only.

  python3 -m unittest discover -s scripts/tests -p 'test_*.py'      (needs PyYAML)
"""
from __future__ import annotations

import unittest
from pathlib import Path

import yaml

KUBERNETES = Path(__file__).resolve().parents[2] / "kubernetes"
DOCS = [d for d in yaml.safe_load_all((KUBERNETES / "seo-agent-55-lab-pool.yaml").read_text()) if d]
BROWSER = next(d for d in DOCS if d["kind"] == "Deployment" and d["metadata"]["name"] == "lab-pool-browser")
POLICY = next(d for d in DOCS if d["kind"] == "NetworkPolicy" and d["metadata"]["name"] == "lab-pool-browser")


class BrowserFailsClosed(unittest.TestCase):
    def test_the_browser_refuses_pages_without_the_proxy(self):
        container = next(c for c in BROWSER["spec"]["template"]["spec"]["containers"] if c["name"] == "browser")
        env = {e["name"]: e.get("value") for e in container["env"]}
        self.assertEqual("true", env["LAB_BROWSER_PROXY_REQUIRED"])
        self.assertIn({"secretRef": {"name": "lab-browser-proxy", "optional": True}}, container["envFrom"])

    def test_public_addresses_only_on_the_proxy_port(self):
        public = [rule for rule in POLICY["spec"]["egress"]
                  if any(peer.get("ipBlock", {}).get("cidr") == "0.0.0.0/0" for peer in rule.get("to", []))]
        self.assertEqual(1, len(public))
        self.assertEqual([{"port": 3128, "protocol": "TCP"}], public[0]["ports"])


if __name__ == "__main__":
    unittest.main()
