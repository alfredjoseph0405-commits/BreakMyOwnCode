# Experiment 002 — Secure: Why the Hell Is My Session Token Travelling in Plaintext?

## What was I trying to find out?

After experimenting with HttpOnly, I moved on to the Secure attribute.

The question was simple: What happens when session cookies are sent over an unencrypted HTTP connection?

## The Setup

My application was issuing session cookies with:

- HttpOnly: True
- Secure: False
- SameSite: Lax
- Max-Age: 3600 seconds
- Path: /

The application was accessed from Kali using HTTP. No HTTPS.

## Time to Break Something

I started capturing traffic on Kali using tcpdump:

```bash
sudo tcpdump -i eth0 -nn -s 0 \
-w ~/secure_cookie_experiment.pcap \
'host 10.0.2.5 and tcp port 80'
```

I logged in, accessed `/properties`, stopped the capture and opened the PCAP in Wireshark.

After applying the `http` filter, I followed the TCP stream.

And boom. My session cookie was sitting right inside the HTTP request.

## What Actually Happened?

Well, I said no Secure, and thus the token was transmitted as is. No encryption, no decoding or anything. Just plaintext sitting in the HTTP header.

**Secure prevents the browser from sending cookies over ordinary HTTP. It does not itself encrypt traffic. That's HTTPS/TLS's job.**

## Evidence — The Crime Scene

- `evidence/secure_cookie.png` — Wireshark Follow TCP Stream showing the session cookie transmitted over HTTP. Session token redacted.

## Current State

The experiment was performed with `Secure=False`.

## What I Learned

Without the Secure attribute, session cookies can travel over unencrypted HTTP connections, so it's practically like handing your sensitive files to an attacker yourself.

HttpOnly protects against direct JavaScript access. Secure protects against cookie transmission over HTTP.

One less hole in the armour. Plenty more to break.

Next up: Testing Secure=True and seeing what happens when the browser tries to send the cookie over HTTP.
