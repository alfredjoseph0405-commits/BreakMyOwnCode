# Experiment 001 — HttpOnly: Why the Hell Can JavaScript Read My Session?

## What was I trying to find out?

I kept seeing this HttpOnly attribute while implementing sessions. Since it was there for a reason, naturally I had to find out what happens when I remove it.

The question was simple: Can JavaScript actually get hold of my session cookie?

## The Setup

My application was issuing session cookies with:

- HttpOnly: True
- Secure: False
- SameSite: Lax
- Max-Age: 3600 seconds
- Path: /

First, I opened DevTools and ran:

`document.cookie`

Nothing. Just an empty string.

But the cookie was sitting right there in Application → Cookies. Interesting.

## Time to Break Something

I changed `httponly=True` to `httponly=False`.

Logged out, logged back in, opened the console and ran the same command again.

And boom. There was my session cookie.

Apparently, JavaScript was perfectly capable of reading it. I had just been telling the browser not to allow it.

## What Actually Happened?

HttpOnly tells the browser not to expose the cookie through JavaScript APIs such as `document.cookie`.

It doesn't stop the browser from attaching that cookie to HTTP requests.

With HttpOnly disabled, JavaScript executing in the application's origin can read the session token.

Now imagine an attacker finding an XSS vulnerability in this application. They could potentially execute JavaScript in the victim's browser, steal the session token and use it to impersonate the victim.

**Important:** I manually executed JavaScript through DevTools. I haven't exploited an actual XSS vulnerability or performed a session hijack yet. That's a separate experiment.

Also, HttpOnly doesn't magically stop XSS. Malicious JavaScript could still perform authenticated actions through the victim's browser, even if it cannot read the cookie directly.

## Evidence — The Crime Scene

- `evidence/js_session_visible.png` — JavaScript can see the session cookie.
- `evidence/session_in_storage.png` — The cookie sitting in browser storage.

## Current State

HttpOnly is deliberately disabled.

The application is now in its intentionally vulnerable state. I'm keeping it this way for further experiments.

## What I Learned

HttpOnly prevents JavaScript from accessing the session cookie through non-HTTP APIs like document.cookie. So if an attacker manages to exploit an XSS vulnerability, they can't directly grab the session cookie this way (assuming HttpOnly is enabled).

Disable it, though, and suddenly JavaScript gets a peek at the keys to the kingdom. That's one possible route to session hijacking.

**HttpOnly misconfiguration is one way to make session hijacking possible, not the only way**. Setting it to True doesn't magically turn the application into Fort Knox. It just closes one particular door.

One less hole in the armour. The castle is still very much under construction.


Next up: Investigate the Secure attribute and find out what happens when session cookies travel over an unencrypted connection.

One less mysterious checkbox. Plenty more to break.
