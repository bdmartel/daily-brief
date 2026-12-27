<?php
// Lessons made on demand (2026-12-27). Ben: "let's make lessons generate only on demand with a
// button in the lessons page". The brief page (public, on GitHub Pages) asks for one here; the Mac
// (tools/lesson_make.py, every 2 minutes from the brief's guard) records it, uploads it and answers.
//
//   GET                        every request                  (Bearer: a device key, or the Mac's token)
//   POST {day}                 ask for that morning's lesson  (either)
//   POST {day, state, src?, why?}   what became of it         (the Mac only)
//
// Same device keys as the poem comments (poem-notes.php?link=1 signs a device in). Only a date is
// ever sent: the words come from the Mac's own lesson.json, so nobody can have other text read out.
// Requests: /var/www/tasks-private/lesson-make.json  {day: {state: waiting|making|ready|failed, t, src, why}}
declare(strict_types=1);

$PRIV = '/var/www/tasks-private';
$REQ = "$PRIV/lesson-make.json";
$DEVICES = "$PRIV/poem-notes-devices.json";

function jread(string $f): array { $d = is_file($f) ? json_decode((string)file_get_contents($f), true) : null; return is_array($d) ? $d : []; }
function jwrite(string $f, array $v): void { $t = "$f.tmp"; file_put_contents($t, json_encode($v, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES)); chmod($t, 0640); rename($t, $f); }

header('Content-Type: application/json');
header('Cache-Control: no-store');
header('Access-Control-Allow-Origin: https://bdmartel.github.io');
header('Access-Control-Allow-Headers: Authorization, Content-Type');
header('Access-Control-Allow-Methods: GET, POST, OPTIONS');
header('Access-Control-Max-Age: 86400');
header('Vary: Origin');
if (($_SERVER['REQUEST_METHOD'] ?? '') === 'OPTIONS') { http_response_code(204); exit; }

function fail(string $m, int $c = 400): void { http_response_code($c); echo json_encode(['error' => $m]); exit; }

$bearer = preg_match('/^Bearer\s+([A-Za-z0-9]{16,128})$/', (string)($_SERVER['HTTP_AUTHORIZATION'] ?? ''), $m) ? $m[1] : '';
$mac = '';
if (is_file("$PRIV/morning-config.php")) { require "$PRIV/morning-config.php"; $mac = defined('MORNING_TOKEN') ? MORNING_TOKEN : ''; }
$isMac = $bearer !== '' && $mac !== '' && hash_equals($mac, $bearer);
if (!$isMac && !($bearer !== '' && isset(jread($DEVICES)[hash('sha256', $bearer)]))) fail('unauthorized', 401);

if ($_SERVER['REQUEST_METHOD'] === 'GET') { echo json_encode(['ok' => true, 'lessons' => (object)jread($REQ)]); exit; }
if ($_SERVER['REQUEST_METHOD'] !== 'POST') fail('method', 405);

$in = json_decode((string)file_get_contents('php://input'), true);
if (!is_array($in)) fail('bad json');
$day = (string)($in['day'] ?? '');
if (!preg_match('/^20\d\d-\d\d-\d\d$/', $day)) fail('bad day');

$lock = fopen("$REQ.lock", 'c'); flock($lock, LOCK_EX);
$all = jread($REQ);
$r = $all[$day] ?? null;
if (isset($in['state'])) {
  if (!$isMac) fail('only the Mac reports', 403);
  if (!in_array($in['state'], ['waiting', 'making', 'ready', 'failed'], true)) fail('bad state');
  $r = ['state' => $in['state'], 't' => time(), 'src' => (string)($in['src'] ?? ''), 'why' => mb_substr((string)($in['why'] ?? ''), 0, 200)];
} elseif (!$r || $r['state'] === 'failed') {        // already asked for, being made or made: leave it be
  $r = ['state' => 'waiting', 't' => time(), 'src' => '', 'why' => ''];
}
$all[$day] = $r;
ksort($all);
jwrite($REQ, $all);
flock($lock, LOCK_UN);
echo json_encode(['ok' => true, 'day' => $day, 'rec' => $r]);
