resource "cloudflare_record" "api" {
  zone_id = var.cloudflare_zone_id
  name    = "api"
  type    = "CNAME"
  # Fly.io allocated hostname — replace with your actual value:
  value   = "linguadoc-api.fly.dev"
  proxied = true
  ttl     = 1
}

resource "cloudflare_record" "root" {
  zone_id = var.cloudflare_zone_id
  name    = "@"
  type    = "CNAME"
  # Vercel allocated hostname — replace with your actual value:
  value   = "cname.vercel-dns.com"
  proxied = true
  ttl     = 1
}

resource "cloudflare_ruleset" "waf_owasp" {
  zone_id     = var.cloudflare_zone_id
  name        = "LinguaDoc WAF (OWASP Core)"
  description = "Enable Cloudflare OWASP Core Ruleset"
  kind        = "zone"
  phase       = "http_request_firewall_managed"

  rules {
    action = "execute"
    action_parameters {
      id = "4814384a9e5d4991b9815dcfc25d2f1f"
    }
    expression  = "true"
    description = "Execute OWASP Core Ruleset"
    enabled     = true
  }
}
