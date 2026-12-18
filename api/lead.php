<?php
/**
 * Lead capture endpoint for the static site.
 *
 * The homepage newsletter form and the /book inquiry form post here. This
 * script creates or updates the contact in ClickFunnels and applies a tag,
 * so ClickFunnels workflows (welcome email, follow-up) can take over.
 *
 * The ClickFunnels API token never ships to the browser and is never
 * committed. It is read from a config file that sits outside public_html:
 *
 *   <domain folder>/private/clickfunnels.php
 *
 * See README.md ("Signup forms") for the file's contents.
 */

declare(strict_types=1);

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');

const DEFAULTS = [
    'api_token'      => '',
    'subdomain'      => 'aigatecrashers',
    'workspace_id'   => 203529,
    // "Site: 50 Free Prompts" and "Site: Speaking Inquiry" in ClickFunnels
    'tags'           => ['newsletter' => 491332, 'booking' => 491333],
    'notify_email'   => 'hello@aigatecrashers.com',
    'from_email'     => 'no-reply@aigatecrashers.com',
    'allowed_hosts'  => ['aigatecrashers.com', 'www.aigatecrashers.com'],
    'user_agent'     => 'AIGatecrashersSite/1.0',
    'rate_limit'     => 5,    // submissions per IP ...
    'rate_window'    => 600,  // ... per this many seconds
];

function respond(int $status, array $body): void
{
    http_response_code($status);
    echo json_encode($body);
    exit;
}

function load_config(): array
{
    $config = DEFAULTS;
    $paths = [
        getenv('CF_CONFIG_FILE') ?: '',
        dirname(__DIR__, 2) . '/private/clickfunnels.php',
    ];
    foreach ($paths as $path) {
        if ($path !== '' && is_file($path)) {
            $loaded = require $path;
            if (is_array($loaded)) {
                $config = array_replace_recursive($config, $loaded);
            }
            break;
        }
    }
    if (getenv('CF_API_TOKEN')) {
        $config['api_token'] = getenv('CF_API_TOKEN');
    }
    return $config;
}

/** Trim, drop control characters and cap the length of a submitted value. */
function field(string $name, int $max, bool $multiline = false): string
{
    $value = $_POST[$name] ?? '';
    if (!is_string($value)) {
        return '';
    }
    $pattern = $multiline ? '/[^\P{C}\n\t]/u' : '/\p{C}/u';
    $value = preg_replace($pattern, '', str_replace("\r", '', $value)) ?? '';
    return mb_substr(trim($value), 0, $max);
}

function same_site(array $config): bool
{
    $source = $_SERVER['HTTP_ORIGIN'] ?? $_SERVER['HTTP_REFERER'] ?? '';
    if ($source === '') {
        return false;
    }
    $host = strtolower((string) parse_url($source, PHP_URL_HOST));
    return in_array($host, $config['allowed_hosts'], true);
}

function rate_limited(array $config): bool
{
    $ip = $_SERVER['REMOTE_ADDR'] ?? 'unknown';
    $file = sys_get_temp_dir() . '/agc-lead-' . hash('sha256', $ip) . '.json';
    $now = time();
    $hits = [];
    if (is_file($file)) {
        $hits = json_decode((string) file_get_contents($file), true) ?: [];
    }
    $hits = array_values(array_filter($hits, fn ($t) => $t > $now - $config['rate_window']));
    if (count($hits) >= $config['rate_limit']) {
        return true;
    }
    $hits[] = $now;
    @file_put_contents($file, json_encode($hits), LOCK_EX);
    return false;
}

/** @return array{0:int,1:array} HTTP status and decoded body */
function cf_request(array $config, string $path, array $payload): array
{
    $base = getenv('CF_API_BASE') ?: 'https://' . $config['subdomain'] . '.myclickfunnels.com/api/v2';
    $ch = curl_init($base . $path);
    curl_setopt_array($ch, [
        CURLOPT_POST           => true,
        CURLOPT_POSTFIELDS     => json_encode($payload),
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT        => 15,
        CURLOPT_HTTPHEADER     => [
            'Authorization: Bearer ' . $config['api_token'],
            'Content-Type: application/json',
            'Accept: application/json',
            'User-Agent: ' . $config['user_agent'],
        ],
    ]);
    $raw = curl_exec($ch);
    $status = (int) curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
    curl_close($ch);
    $body = is_string($raw) ? json_decode($raw, true) : null;
    return [$status, is_array($body) ? $body : []];
}

/**
 * Create or update the contact, then apply the tag.
 *
 * The tag goes through the applied_tags endpoint on purpose: sending tag_ids
 * with the upsert would replace every tag the contact already has.
 */
function send_to_clickfunnels(array $config, array $contact, int $tagId): bool
{
    if ($config['api_token'] === '') {
        error_log('lead.php: ClickFunnels API token is not configured');
        return false;
    }
    [$status, $body] = cf_request(
        $config,
        '/workspaces/' . $config['workspace_id'] . '/contacts/upsert',
        ['contact' => $contact]
    );
    if ($status < 200 || $status >= 300 || empty($body['id'])) {
        error_log('lead.php: contact upsert failed with HTTP ' . $status);
        return false;
    }
    if ($tagId > 0) {
        [$tagStatus] = cf_request(
            $config,
            '/contacts/' . $body['id'] . '/applied_tags',
            ['contacts_applied_tag' => ['tag_id' => $tagId]]
        );
        // 422 means the contact already has this tag, which is fine.
        if (($tagStatus < 200 || $tagStatus >= 300) && $tagStatus !== 422) {
            error_log('lead.php: applying tag failed with HTTP ' . $tagStatus);
            return false;
        }
    }
    return true;
}

/** Keep a copy of a lead ClickFunnels did not accept, so it is not lost. */
function save_failed_lead(array $lead): void
{
    $dir = dirname(__DIR__, 2) . '/private';
    if (is_dir($dir) && is_writable($dir)) {
        $line = json_encode(['at' => gmdate('c')] + $lead) . "\n";
        @file_put_contents($dir . '/leads-not-sent.log', $line, FILE_APPEND | LOCK_EX);
    }
}

function notify_booking(array $config, array $lead, bool $inClickFunnels): bool
{
    if ($config['notify_email'] === '') {
        return false;
    }
    $lines = [
        'New speaking inquiry from aigatecrashers.com/book',
        '',
        'Name: ' . $lead['name'],
        'Organization: ' . $lead['organization'],
        'Email: ' . $lead['email'],
        'Phone: ' . ($lead['phone'] ?: 'not given'),
        'Event type: ' . $lead['event_type'],
        'Approximate date: ' . ($lead['event_date'] ?: 'not given'),
        'Virtual or in-person: ' . ($lead['format'] ?: 'not given'),
        'Heard about Keith from: ' . ($lead['referral'] ?: 'not given'),
        '',
        'About the event:',
        $lead['message'],
        '',
        $inClickFunnels
            ? 'This contact is saved in ClickFunnels with the speaking inquiry tag.'
            : 'ClickFunnels did not accept this contact, so this email is the only copy.',
    ];
    $headers = [
        'From: AI Gatecrashers <' . $config['from_email'] . '>',
        'Reply-To: ' . $lead['email'],
        'Content-Type: text/plain; charset=utf-8',
    ];
    $subject = 'Speaking inquiry: ' . $lead['name'] . ' (' . $lead['organization'] . ')';
    return @mail($config['notify_email'], $subject, implode("\n", $lines), implode("\r\n", $headers));
}

// ---------------------------------------------------------------------------

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    header('Allow: POST');
    respond(405, ['ok' => false, 'error' => 'method_not_allowed']);
}

$config = load_config();

if (!same_site($config)) {
    respond(403, ['ok' => false, 'error' => 'forbidden']);
}

// Honeypot: real visitors never see or fill this field. Bots get a fake success.
if (field('_gotcha', 200) !== '') {
    respond(200, ['ok' => true]);
}

$form = field('form', 20);
$email = strtolower(field('email', 254));

if (!in_array($form, ['newsletter', 'booking'], true)) {
    respond(400, ['ok' => false, 'error' => 'unknown_form']);
}
if (filter_var($email, FILTER_VALIDATE_EMAIL) === false) {
    respond(422, ['ok' => false, 'error' => 'invalid_email']);
}
if (rate_limited($config)) {
    respond(429, ['ok' => false, 'error' => 'too_many_requests']);
}

if ($form === 'newsletter') {
    $sent = send_to_clickfunnels($config, ['email_address' => $email], (int) $config['tags']['newsletter']);
    if (!$sent) {
        save_failed_lead(['form' => 'newsletter', 'email' => $email]);
        respond(502, ['ok' => false, 'error' => 'not_saved']);
    }
    respond(200, ['ok' => true]);
}

// Booking inquiry
$lead = [
    'form'         => 'booking',
    'email'        => $email,
    'name'         => field('name', 120),
    'organization' => field('organization', 160),
    'phone'        => field('phone', 40),
    'event_type'   => field('event_type', 80),
    'event_date'   => field('event_date', 80),
    'format'       => field('format', 40),
    'message'      => field('message', 5000, true),
    'referral'     => field('referral', 200),
];

foreach (['name', 'organization', 'event_type', 'message'] as $required) {
    if ($lead[$required] === '') {
        respond(422, ['ok' => false, 'error' => 'missing_' . $required]);
    }
}

$nameParts = preg_split('/\s+/', $lead['name'], 2);
$contact = [
    'email_address'     => $email,
    'first_name'        => $nameParts[0],
    // Blank optional answers are left out so they don't wipe earlier values.
    'custom_attributes' => array_filter([
        'speaking_organization'  => $lead['organization'],
        'speaking_event_type'    => $lead['event_type'],
        'speaking_event_date'    => $lead['event_date'],
        'speaking_event_format'  => $lead['format'],
        'speaking_event_details' => $lead['message'],
        'speaking_referral'      => $lead['referral'],
    ], fn ($value) => $value !== ''),
];
if (!empty($nameParts[1])) {
    $contact['last_name'] = $nameParts[1];
}
if ($lead['phone'] !== '') {
    $contact['phone_number'] = $lead['phone'];
}

$sent = send_to_clickfunnels($config, $contact, (int) $config['tags']['booking']);
if (!$sent && $lead['phone'] !== '') {
    // ClickFunnels rejects phone numbers it cannot parse. Retry without it;
    // the number still reaches Keith in the notification email.
    unset($contact['phone_number']);
    $contact['custom_attributes']['speaking_phone'] = $lead['phone'];
    $sent = send_to_clickfunnels($config, $contact, (int) $config['tags']['booking']);
}
$mailed = notify_booking($config, $lead, $sent);

if (!$sent) {
    save_failed_lead($lead);
}
if (!$sent && !$mailed) {
    respond(502, ['ok' => false, 'error' => 'not_saved']);
}
respond(200, ['ok' => true]);
