# AI Gatecrashers Store

This is the static storefront for [aigatecrashers.com/store/](https://aigatecrashers.com/store/).

## Signup forms

The homepage newsletter form and the `/book` inquiry form post to `api/lead.php`
on this site. That script creates or updates the contact in ClickFunnels
(workspace "AI Gatecrashers") and applies a tag:

| Form | ClickFunnels tag | Also |
| --- | --- | --- |
| Homepage "50 starter prompts" | `Site: 50 Free Prompts` | |
| `/book` speaking inquiry | `Site: Speaking Inquiry` | Emails the inquiry to hello@aigatecrashers.com and stores the answers as `speaking_*` custom attributes |

Anything that should happen after signup (sending the 50 prompts, follow-up
emails) belongs in a ClickFunnels workflow with the trigger "Applied Tag".

### One-time server setup

The ClickFunnels API token is a secret, so it is not in this repo. On Hostinger,
create `private/clickfunnels.php` next to `public_html` (not inside it):

```php
<?php
return [
    'api_token' => 'PASTE_CLICKFUNNELS_API_TOKEN',
];
```

Get the token in ClickFunnels under Team Settings, Developer Portal, Add new
platform application. Other settings (tag ids, notification address, rate
limit) have defaults at the top of `api/lead.php` and can be overridden in the
same file.

If ClickFunnels rejects a signup, the visitor sees an error with the contact
email, and the lead is appended to `private/leads-not-sent.log`.

### The 50 starter prompts

The free pack lives at `/free/50-starter-prompts/` (noindex, so it stays out of
search and the sitemap). The ClickFunnels workflow "Site: 50 Free Prompts
delivery" emails a link to it when the `Site: 50 Free Prompts` tag is applied.
