<?php
// days.benmartel.com: each day Ben has had, pressed (his ask of Dec 27, 2026). Behind the one sign-in, his only.
// / shows the newest day, /2026-12-26 that one. /say is the free voice (the paid one is never offered here). /state keeps his place in each day, his speed and his voice.
// Pages are built each morning by tools/day_page.py in the daily-brief project.
require_once '/var/www/signin/lib/bm.php'; bm_gate();
require_once '/var/www/readaloud/lib/say.php';
const P = '/var/www/days/private';
header('Cache-Control: no-store');
$path = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH) ?: '/';
if ($path === '/say') say_route('days', false);
if ($path === '/state') {
  $fh = fopen(P . '/state.json', 'c+'); if (!$fh || !flock($fh, LOCK_EX)) { http_response_code(500); exit; }
  $s = json_decode(stream_get_contents($fh) ?: '', true); if (!is_array($s)) $s = [];
  $s += ['pos' => [], 'rate' => 1, 'voice' => 'af_heart']; $day = $_GET['day'] ?? '';
  if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $in = json_decode(file_get_contents('php://input') ?: '', true); if (!is_array($in)) $in = [];
    $day = $in['day'] ?? '';
    if (isset($in['pos']) && is_string($day) && is_file(P . "/pages/" . basename($day) . '.html')) $s['pos'][basename($day)] = round(max(0, min(7200, (float)$in['pos'])), 1);
    if (isset($in['rate'])) $s['rate'] = max(.5, min(2, (float)$in['rate']));
    if (in_array($in['voice'] ?? '', SAYV, true)) $s['voice'] = $in['voice'];
    ftruncate($fh, 0); rewind($fh); fwrite($fh, json_encode(['pos' => (object)$s['pos']] + $s)); fflush($fh);
  }
  flock($fh, LOCK_UN); header('Content-Type: application/json; charset=utf-8');
  echo json_encode(['pos' => is_string($day) ? ($s['pos'][$day] ?? 0) : 0, 'rate' => $s['rate'], 'voice' => $s['voice']]); exit;
}
$all = json_decode((string)@file_get_contents(P . '/pages/index.json'), true) ?: [];
usort($all, fn($a, $b) => strcmp($b['day'], $a['day']));
$day = $path === '/' || $path === '/index.php' ? ($all[0]['day'] ?? '') : (preg_match('#^/(\d{4}-\d\d-\d\d)$#', $path, $m) ? $m[1] : '');
if ($day === '' || !is_file(P . "/pages/$day.html")) { http_response_code(404); echo 'Not found.'; exit; }
$h = fn($t) => htmlspecialchars((string)$t, ENT_QUOTES);
$list = '';
foreach ($all as $d) if ($d['day'] !== $day) $list .= '<a href="/' . $h($d['day']) . '"><span>' . $h($d['title']) . '</span><span class="lab">' . date('D M j', strtotime($d['day'] . ' 12:00')) . '</span></a>';
if ($list !== '') $list = '<section class="b-sec a-end a-links a-days"><h2>Other days</h2>' . $list . '</section>';
say_near();
header('Content-Type: text/html; charset=utf-8'); echo str_replace('<!--EARLIER-->', $list, (string)file_get_contents(P . "/pages/$day.html"));
