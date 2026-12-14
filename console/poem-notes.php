<?php
// Poem notes: what Ben says about the morning poems, saved on the server (2026-12-13).
// Ben: "allow me to comment on poems on the brief page so you can capture what i like and
// don't like and integrate". The brief page (public, on GitHub Pages) posts here; the Mac
// reads it each morning (tools/poem_notes.py) and feeds it to the poem prompt.
//
//   GET  ?link=1   sign this device in: needs the shared benmartel.com sign-in (bm_sess), then
//                  sends the browser back to the brief page with a device key in the #fragment.
//   GET            every note            (Bearer: a device key, or the Mac's console token)
//   POST {day, first?, verdict?, line?:{i,text,m}, add?:{text}, del?:id}   change one morning's notes
//
// A cookie can't do this: the page lives on github.io, and iPhone Safari drops cross-site cookies.
// Notes:   /var/www/tasks-private/poem-notes.json          {day: {first, verdict, lines, comments, t}}
// Devices: /var/www/tasks-private/poem-notes-devices.json  {sha256(key): {t, ua}}
declare(strict_types=1);
date_default_timezone_set('America/New_York');

const PN_PAGE = 'https://bdmartel.github.io/daily-brief/';
const PN_ORIGIN = 'https://bdmartel.github.io';
const PN_SELF = 'https://tasks.benmartel.com/morning/poem-notes.php';
$PRIV = '/var/www/tasks-private';
$NOTES = "$PRIV/poem-notes.json";
$DEVICES = "$PRIV/poem-notes-devices.json";

function jread(string $f): array { $d = is_file($f) ? json_decode((string)file_get_contents($f), true) : null; return is_array($d) ? $d : []; }
function jwrite(string $f, array $v): void { $t = "$f.tmp"; file_put_contents($t, json_encode($v, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES)); chmod($t, 0640); rename($t, $f); }
function clean(string $s, int $max): string {
  $s = preg_replace('/[\x00-\x08\x0B\x0C\x0E-\x1F]/u', '', $s) ?? '';
  return trim(mb_substr($s, 0, $max));
}

// ---- sign a device in (top-level visit, so the shared sign-in cookie is sent) ----
if (isset($_GET['link'])) {
  session_name('bm_sess');
  session_set_cookie_params(['lifetime' => 7776000, 'path' => '/', 'domain' => '.benmartel.com', 'secure' => true, 'httponly' => true, 'samesite' => 'Lax']);
  session_start();
  $ok = !empty($_SESSION['ok']);
  session_write_close();
  header('Cache-Control: no-store');
  header('Referrer-Policy: no-referrer');
  if (!$ok) { header('Location: https://claude.benmartel.com/?next=' . rawurlencode(PN_SELF . '?link=1')); exit; }
  $key = bin2hex(random_bytes(24));
  $lock = fopen("$DEVICES.lock", 'c'); flock($lock, LOCK_EX);
  $dev = jread($DEVICES);
  $dev[hash('sha256', $key)] = ['t' => time(), 'ua' => clean((string)($_SERVER['HTTP_USER_AGENT'] ?? ''), 160)];
  uasort($dev, fn($a, $b) => ($b['t'] ?? 0) <=> ($a['t'] ?? 0));
  $dev = array_slice($dev, 0, 20, true);          // the 20 newest devices stay signed in
  jwrite($DEVICES, $dev);
  flock($lock, LOCK_UN);
  header('Location: ' . PN_PAGE . '#pn=' . $key);
  exit;
}

// ---- the API (called from the page with fetch, or by the Mac) ----
header('Content-Type: application/json');
header('Cache-Control: no-store');
header('Access-Control-Allow-Origin: ' . PN_ORIGIN);
header('Access-Control-Allow-Headers: Authorization, Content-Type');
header('Access-Control-Allow-Methods: GET, POST, OPTIONS');
header('Access-Control-Max-Age: 86400');
header('Vary: Origin');
if (($_SERVER['REQUEST_METHOD'] ?? '') === 'OPTIONS') { http_response_code(204); exit; }

function fail(string $m, int $c = 400): void { http_response_code($c); echo json_encode(['error' => $m]); exit; }

$bearer = preg_match('/^Bearer\s+([A-Za-z0-9]{16,128})$/', (string)($_SERVER['HTTP_AUTHORIZATION'] ?? ''), $m) ? $m[1] : '';
$mac = '';
if (is_file("$PRIV/morning-config.php")) { require "$PRIV/morning-config.php"; $mac = defined('MORNING_TOKEN') ? MORNING_TOKEN : ''; }
$authed = $bearer !== '' && (($mac !== '' && hash_equals($mac, $bearer)) || isset(jread($DEVICES)[hash('sha256', $bearer)]));
if (!$authed) fail('unauthorized', 401);

if ($_SERVER['REQUEST_METHOD'] === 'GET') { echo json_encode(['ok' => true, 'notes' => (object)jread($NOTES)], JSON_UNESCAPED_UNICODE); exit; }
if ($_SERVER['REQUEST_METHOD'] !== 'POST') fail('method', 405);

$in = json_decode((string)file_get_contents('php://input'), true);
if (!is_array($in)) fail('bad json');
$day = (string)($in['day'] ?? '');
if (!preg_match('/^20\d\d-\d\d-\d\d$/', $day)) fail('bad day');
$MARKS = ['like', 'dislike', ''];

$lock = fopen("$NOTES.lock", 'c'); flock($lock, LOCK_EX);
$all = jread($NOTES);
$r = $all[$day] ?? [];
$r += ['first' => '', 'verdict' => '', 'lines' => [], 'comments' => []];
if (isset($in['first']) && is_string($in['first']) && $in['first'] !== '') $r['first'] = clean($in['first'], 200);
if (array_key_exists('verdict', $in)) {
  if (!in_array($in['verdict'], $MARKS, true)) fail('bad verdict');
  $r['verdict'] = $in['verdict'];
}
if (isset($in['line']) && is_array($in['line'])) {
  $i = (int)($in['line']['i'] ?? -1); $mk = $in['line']['m'] ?? null;
  if ($i < 0 || $i > 200 || !in_array($mk, $MARKS, true)) fail('bad line');
  if ($mk === '') unset($r['lines'][(string)$i]);
  else $r['lines'][(string)$i] = ['m' => $mk, 'text' => clean((string)($in['line']['text'] ?? ''), 300), 't' => time()];
}
if (isset($in['add']) && is_array($in['add'])) {
  $text = clean((string)($in['add']['text'] ?? ''), 2000);
  if ($text === '') fail('empty comment');
  if (count($r['comments']) >= 50) fail('too many comments on this poem');
  $r['comments'][] = ['id' => bin2hex(random_bytes(5)), 't' => time(), 'text' => $text];
}
if (isset($in['del']) && is_string($in['del'])) {
  $r['comments'] = array_values(array_filter($r['comments'], fn($c) => ($c['id'] ?? '') !== $in['del']));
}
$r['t'] = time();
if ($r['verdict'] === '' && !$r['lines'] && !$r['comments']) unset($all[$day]);
else { $r['lines'] = (object)$r['lines']; $all[$day] = $r; }   // always a {line number: mark} object, never a list
ksort($all);
jwrite($NOTES, $all);
flock($lock, LOCK_UN);
echo json_encode(['ok' => true, 'day' => $day, 'rec' => $all[$day] ?? null], JSON_UNESCAPED_UNICODE);
