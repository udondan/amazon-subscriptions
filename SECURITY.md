# Security

## Reporting a vulnerability

Please report vulnerabilities privately through
[GitHub security advisories](https://github.com/udondan/amazon-subscriptions/security/advisories/new), not in a public
issue.

## Scope

amazon-subscriptions reads the Subscribe & Save pages of your own Amazon account and prints them as text or JSON. It
sends requests only to the Amazon site you choose, with the session of amazon-auth.

It only reads. Every URL is checked against the allow-list `READ_ONLY_URLS` in `amazon_subscriptions/pages.py` before
it is requested, including its host, so links and forms that change subscriptions (skip, pause, cancel, change
quantity or interval, deliver now) are refused before they are sent.

`login` asks for your e-mail address, your password and, if enabled, a one-time password. They are sent to Amazon only
and never stored. The session cookies are stored by amazon-auth in `~/.config/amazonorders/cookies.<site>.json` and
shared with amazon-orders. Anyone who can read that file can use your Amazon session. `logout` ends the session.

The pages contain personal data: your name, address, subscriptions, order numbers and IDs. They are written to disk in
two cases:

- A page that could not be read is saved to `~/.cache/amazon-subscriptions/failed` (or below `$XDG_CACHE_HOME`), also
  without `--debug`, so its structure can be analyzed.
- With `--debug`, every loaded page is written to the output directory (`./output` by default, or `--output-dir`).

These files are not anonymized. Delete them when you no longer need them, and never share them unchanged.
`scripts/anonymize_fixtures.py` and `scripts/privacy_scan.py` help to anonymize pages, see
[CONTRIBUTING.md](CONTRIBUTING.md).
