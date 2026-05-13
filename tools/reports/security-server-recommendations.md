# Server-Side Security Recommendations

These headers and config rules cannot be set from a static HTML/CSS/JS bundle —
they MUST be configured by the hosting provider or web server. The site already
delivers what it can via `<meta>` tags (CSP, referrer policy, theme-color);
everything below is the production-deploy layer.

## Response headers

```
Strict-Transport-Security: max-age=63072000; includeSubDomains; preload
X-Frame-Options: DENY
X-Content-Type-Options: nosniff
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), magnetometer=(), accelerometer=(), gyroscope=(), interest-cohort=()
Cross-Origin-Opener-Policy: same-origin
Cross-Origin-Resource-Policy: same-site
```

`Cross-Origin-Embedder-Policy: require-corp` is intentionally NOT recommended —
it would block any third-party image (Google review thumbnails, etc.) that
doesn't return a CORP header. Enable only if you confirm every embed has one.

## HTTPS

Force HTTPS for every HTTP request. Enable HSTS preload only AFTER you've
verified the cert is valid and renewed automatically (Let's Encrypt is fine).

## Forbidden paths

Block public access to these regardless of upload state:

```
/.git/                       -> 404 / deny
/.env, /.env.*               -> 404 / deny
/tools/                      -> 404 / deny (Python scripts, audit reports)
/src/                        -> 404 / deny (CSS source modules)
/*.bak, /*.orig, /*.swp      -> 404 / deny
/.DS_Store, /Thumbs.db       -> 404 / deny
```

## Apache `.htaccess` sample

```apache
# Force HTTPS
RewriteEngine On
RewriteCond %{HTTPS} !=on
RewriteRule ^ https://%{HTTP_HOST}%{REQUEST_URI} [L,R=301]

# Security headers
<IfModule mod_headers.c>
  Header always set Strict-Transport-Security "max-age=63072000; includeSubDomains; preload"
  Header always set X-Frame-Options "DENY"
  Header always set X-Content-Type-Options "nosniff"
  Header always set Referrer-Policy "strict-origin-when-cross-origin"
  Header always set Permissions-Policy "camera=(), microphone=(), geolocation=(), payment=()"
  Header always set Cross-Origin-Opener-Policy "same-origin"
</IfModule>

# Deny sensitive paths
RedirectMatch 404 /\.git
RedirectMatch 404 /\.env
RedirectMatch 404 ^/tools/
RedirectMatch 404 ^/src/
RedirectMatch 404 \.bak$
RedirectMatch 404 \.orig$
RedirectMatch 404 \.swp$
RedirectMatch 404 /\.DS_Store
RedirectMatch 404 /Thumbs\.db

# Block hidden files generally
<FilesMatch "^\.">
  Require all denied
</FilesMatch>
```

## Nginx sample

```nginx
server {
  listen 80;
  server_name davidnaumannlaw.com www.davidnaumannlaw.com;
  return 301 https://www.davidnaumannlaw.com$request_uri;
}

server {
  listen 443 ssl http2;
  server_name www.davidnaumannlaw.com;

  add_header Strict-Transport-Security "max-age=63072000; includeSubDomains; preload" always;
  add_header X-Frame-Options "DENY" always;
  add_header X-Content-Type-Options "nosniff" always;
  add_header Referrer-Policy "strict-origin-when-cross-origin" always;
  add_header Permissions-Policy "camera=(), microphone=(), geolocation=(), payment=()" always;
  add_header Cross-Origin-Opener-Policy "same-origin" always;

  location ~ /\.git { return 404; }
  location ~ /\.env { return 404; }
  location ^~ /tools/ { return 404; }
  location ^~ /src/ { return 404; }
  location ~ \.(bak|orig|swp)$ { return 404; }
  location = /.DS_Store { return 404; }
  location = /Thumbs.db { return 404; }
}
```

## Netlify (`netlify.toml`)

```toml
[[headers]]
  for = "/*"
  [headers.values]
    Strict-Transport-Security = "max-age=63072000; includeSubDomains; preload"
    X-Frame-Options = "DENY"
    X-Content-Type-Options = "nosniff"
    Referrer-Policy = "strict-origin-when-cross-origin"
    Permissions-Policy = "camera=(), microphone=(), geolocation=(), payment=()"
    Cross-Origin-Opener-Policy = "same-origin"

[[redirects]]
  from = "/.git/*"
  to   = "/404.html"
  status = 404
  force = true

[[redirects]]
  from = "/tools/*"
  to   = "/404.html"
  status = 404
  force = true

[[redirects]]
  from = "/src/*"
  to   = "/404.html"
  status = 404
  force = true
```

## Vercel (`vercel.json`)

```json
{
  "headers": [
    { "source": "/(.*)",
      "headers": [
        { "key": "Strict-Transport-Security", "value": "max-age=63072000; includeSubDomains; preload" },
        { "key": "X-Frame-Options", "value": "DENY" },
        { "key": "X-Content-Type-Options", "value": "nosniff" },
        { "key": "Referrer-Policy", "value": "strict-origin-when-cross-origin" },
        { "key": "Permissions-Policy", "value": "camera=(), microphone=(), geolocation=(), payment=()" },
        { "key": "Cross-Origin-Opener-Policy", "value": "same-origin" }
      ]
    }
  ]
}
```

## Cloudflare Pages (`_headers`)

```
/*
  Strict-Transport-Security: max-age=63072000; includeSubDomains; preload
  X-Frame-Options: DENY
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()
  Cross-Origin-Opener-Policy: same-origin
```

## CSP tightening (future improvement)

The site currently uses `script-src 'self' 'unsafe-inline'` (via `<meta>`) so
that the page-loader inline script and the per-page search-modal inline script
can run. To tighten this:

1. Move every inline `<script>` into an external `assets/js/*.js` file, OR
2. Hash each inline script's content with SHA-256 and add the corresponding
   `'sha256-...'` token to `script-src`.

That removes the need for `'unsafe-inline'` and gives proper script-injection
protection.
