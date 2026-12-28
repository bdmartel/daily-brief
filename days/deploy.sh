#!/usr/bin/env bash
# Deploy days.benmartel.com, the daily reflection pages. tools/day_page.py runs this after building them into days/private/site (never in git: the repo is public).
# Safe to run again; never touches his saved places. The voice may only say the sentences in lines-days.json.
set -euo pipefail
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
HOST="root@178.128.155.186"; DOMAIN="days.benmartel.com"; ROOT="/var/www/days"; HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; SITE="$HERE/private/site"
[ -s "$SITE/index.json" ] || { echo "nothing built" >&2; exit 1; }
ssh "$HOST" "mkdir -p $ROOT/app $ROOT/private/pages"
rsync -t "$HERE/site/index.php" "$HOST:$ROOT/app/index.php"
rsync -rt "$SITE/" --exclude lines-days.json --exclude whole-days.json "$HOST:$ROOT/private/pages/"
rsync -t "$SITE/lines-days.json" "$SITE/whole-days.json" "$HOST:/var/www/readaloud/data/"
ssh "$HOST" "[ -f $ROOT/private/state.json ] || echo '{}' > $ROOT/private/state.json; chown www-data:www-data /var/www/readaloud/data/lines-days.json /var/www/readaloud/data/whole-days.json; chmod 640 /var/www/readaloud/data/whole-days.json; chown -R www-data:www-data $ROOT; find $ROOT/private -type d -exec chmod 750 {} \;; find $ROOT/private -type f -exec chmod 640 {} \;; php -l $ROOT/app/index.php"
if ! ssh "$HOST" "test -d /etc/letsencrypt/live/$DOMAIN"; then
  ssh "$HOST" "cat > /etc/nginx/sites-available/$DOMAIN" <<NGINX
server { listen 80; listen [::]:80; server_name $DOMAIN; root $ROOT/app; location ^~ /.well-known/acme-challenge/ { default_type "text/plain"; } location / { return 404; } }
NGINX
  ssh "$HOST" "ln -sf /etc/nginx/sites-available/$DOMAIN /etc/nginx/sites-enabled/$DOMAIN && nginx -t && systemctl reload nginx && certbot certonly --webroot -w $ROOT/app -d $DOMAIN --non-interactive --agree-tos -m bdmartel@gmail.com --keep-until-expiring"
fi
ssh "$HOST" "grep -q 'homeicon\|listen 443' /etc/nginx/sites-available/$DOMAIN 2>/dev/null" || NEW=1
[ -z "${NEW:-}" ] || ssh "$HOST" "cat > /etc/nginx/sites-available/$DOMAIN" <<NGINX
server { listen 80; listen [::]:80; server_name $DOMAIN; location ^~ /.well-known/acme-challenge/ { root $ROOT/app; default_type "text/plain"; } location / { return 301 https://\$host\$request_uri; } }
server {
    listen 443 ssl http2; listen [::]:443 ssl http2;
    server_name $DOMAIN;
    root $ROOT/app;
    index index.php;
    ssl_certificate     /etc/letsencrypt/live/$DOMAIN/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/$DOMAIN/privkey.pem;
    include /etc/letsencrypt/options-ssl-nginx.conf;
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;
    add_header Strict-Transport-Security "max-age=31536000" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;
    add_header Referrer-Policy "no-referrer" always;
    add_header X-Robots-Tag "noindex, nofollow" always;
    location = /index.php { include snippets/fastcgi-php.conf; fastcgi_pass unix:/run/php/php-fpm.sock; }
    location ~ \.php\$ { return 404; }
    location ~ /\. { deny all; }
    location / { try_files \$uri /index.php\$is_args\$args; }
}
NGINX
[ -z "${NEW:-}" ] || { ssh "$HOST" "nginx -t 2>&1 | tail -1 && systemctl reload nginx"; sleep 4; }
BAD=0
for p in / /2026-12-26 /say /state /index.json; do C=$(curl -s -o /dev/null -w "%{http_code}" "https://$DOMAIN$p"); echo "signed out $p -> $C"; [ "$C" != 200 ] || BAD=1; done
[ "$BAD" = 0 ] || { echo "OPEN TO ANYONE: taking the pages down" >&2; ssh "$HOST" "chmod 000 $ROOT/private/pages"; exit 1; }
# The free voice makes any reading not made yet, in the voice he last picked, so Listen starts at once (Ben, Dec 27, 2026: "Make the free version ahead"). Free, on the Mac; say_make refuses the paid voice.
ssh "$HOST" "sudo -u www-data php" <<'PHP' || echo "voice not asked for ahead; the first tap will make it"
<?php require '/var/www/readaloud/lib/say.php';
$v = json_decode((string)@file_get_contents('/var/www/days/private/state.json'), true)['voice'] ?? ''; $v = in_array($v, SAYV, true) ? $v : 'af_heart';
foreach (json_decode((string)file_get_contents(SAYD . '/whole-days.json'), true) as $day => $u) echo $day, ' ', say_make('days', $u, [$v]), PHP_EOL;
PHP
echo "DONE -> https://$DOMAIN"
