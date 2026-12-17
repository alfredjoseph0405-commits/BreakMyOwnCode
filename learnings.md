# Experiment 003 — Secure Cookies: From Plaintext Sessions to HTTPS

## Objective

Investigate how session cookies can be exposed over unencrypted HTTP, understand the purpose of the `Secure` cookie attribute, configure HTTPS using OpenSSL and Nginx, and verify browser-side cookie security.

The goal wasn't just to change a boolean value and call it a day. I wanted to understand the entire chain: private keys, certificates, TLS, certificate trust, browser behaviour, and how all of this protects an authenticated session.

---

## 1. The Problem — Our Session Cookie Was Travelling in Plaintext

In the previous experiment, I investigated the `HttpOnly` attribute.

Although JavaScript couldn't directly read the session cookie, the application was still communicating over HTTP.

That meant the session cookie could potentially be captured by someone monitoring the network.

A session cookie is effectively a bearer credential. Whoever possesses a valid token may be able to use that session.

I captured the HTTP traffic and inspected it using Wireshark.

Using the HTTP display filter and Follow TCP Stream, I could see the session cookie directly inside the request headers.

### What did this prove?

The problem wasn't that the session cookie was inherently insecure.

The problem was that it was being transmitted through an unencrypted communication channel.

This was the reason I needed HTTPS.

---

## 2. Understanding the Secure Attribute

The `Secure` attribute tells the browser that a cookie should only be sent over secure connections.

There is an important distinction:

- `Secure` does not encrypt the cookie.
- HTTPS/TLS encrypts the communication channel.
- `Secure=True` instructs the browser to restrict cookie transmission to secure connections.

In other words, TLS protects the transport, while the Secure attribute enforces a browser-side restriction.

Time to bring OpenSSL into the picture.

---

## 3. Generating the Server Private Key Using OpenSSL

I decided to configure HTTPS using a self-signed X.509 certificate.

For the cryptographic key, I used Elliptic Curve Cryptography (ECC) with the P-256 curve.

### A little ECC understanding

I'm not exactly a crypto math guy, but what I understood was that ECC uses points on an elliptic curve.

Using the private scalar, we can derive the public key through some stuff.

Going backwards and recovering the private scalar from the public key is computationally infeasible for appropriately selected parameters using known classical methods.

Basically, deriving the public key is practical. Reversing that process need Infinity Gauntlet.

### Private-key protection

After generating the EC private key, I restricted its file permissions so ordinary users could not read it.

The private key must remain secret because possession of it could allow an attacker to impersonate the server.

---

## 4. Generating a Self-Signed X.509 Certificate

With the private key generated, I needed a certificate that could be presented by the server during the TLS handshake.

I used OpenSSL to generate a self-signed X.509 certificate.

The certificate was configured with the following properties:

| Property                 | Configuration         |
| ------------------------ | --------------------- |
| Public-key algorithm     | Elliptic Curve        |
| Curve                    | P-256                 |
| Signature algorithm      | ECDSA with SHA-256    |
| Subject                  | Lab server identity   |
| Subject Alternative Name | Server IP address     |
| Basic Constraints        | CA\:FALSE             |
| Key Usage                | Digital Signature     |
| Extended Key Usage       | Server Authentication |
| Validity                 | 365 days              |

### Understanding the extensions

**Subject Alternative Name (SAN)**

SAN identifies the hostname or IP address for which the certificate is valid.

Modern clients use SAN for hostname and IP verification rather than relying on the Common Name alone.

**Basic Constraints**

`CA:FALSE` indicates that the certificate is not a Certificate Authority certificate.

**Key Usage**

Digital Signature specifies the permitted cryptographic use of the certificate's public key.

**Extended Key Usage**

Server Authentication identifies the intended purpose as TLS server authentication.

### An important distinction

`CA:FALSE` does not mean a certificate is self-signed.

It simply means the certificate is not intended to act as a CA certificate.

A self-signed certificate can still be explicitly trusted by a client.

---

## 5. Understanding CSR, PEM and Fullchain

While working with OpenSSL, I also explored how a normal CA-issued certificate workflow works.

Our lab uses a self-signed certificate, but a typical CA-issued certificate workflow looks different.

### The normal CA-issued workflow

1. Generate a private key.
2. Generate a Certificate Signing Request (CSR).
3. Submit the CSR to a Certificate Authority.
4. The CA validates the requested identity.
5. The CA signs and issues the certificate.
6. The server receives its certificate and required intermediate certificates.

A CSR contains:

- The public key.
- Requested subject information.
- A signature generated using the corresponding private key.

The CSR proves possession of the private key. It does not independently prove ownership of a domain or IP address.

The CA performs identity validation separately.

The server's private key is never sent to the CA.

### What is PEM?

PEM stands for Privacy-Enhanced Mail.

It is a text-based encoding format commonly used to represent certificates, private keys and CSRs.

A PEM certificate uses delimiters such as:

`-----BEGIN CERTIFICATE-----`

PEM is a format, not an encryption algorithm or a special type of certificate.

### What is fullchain.pem?

A typical fullchain contains:

1. The server certificate.
2. The intermediate certificate or certificates, arranged in chain order.

The root certificate is normally omitted because clients already have trusted root certificates in their trust stores.

A fullchain is a collection of certificates presented together. It does not combine them into a single certificate.

Our self-signed lab setup did not require a CSR or fullchain because the certificate was generated directly.

---

## 6. Inspecting the Generated Certificate

After generating the certificate, I inspected its X.509 properties.

I verified:

- Subject and Issuer.
- Validity period.
- Public-key algorithm.
- Signature algorithm.
- Subject Alternative Name.
- Basic Constraints.
- Key Usage.
- Extended Key Usage.

The Subject and Issuer matched, confirming that the certificate was self-signed.

The certificate also contained the expected EC public key and server-authentication extensions.

---

## 7. Configuring Nginx for HTTPS

Generating a certificate was only half the job. The web server still needed to use it.

I configured Nginx to:

- Accept HTTP connections.
- Accept HTTPS connections.
- Use the generated certificate and private key for TLS.
- Support TLS 1.2 and TLS 1.3.
- Forward application requests to the backend.

Nginx handled TLS termination, while the application continued operating behind it.

### What is TLS termination?

TLS termination means that the server handling the incoming HTTPS connection decrypts the traffic before forwarding the request to the backend application.

This allows the application to operate behind a reverse proxy without independently handling the external TLS connection.

The Nginx configuration was tested and successfully reloaded.

HTTPS was now available.

---

## 8. Testing HTTPS Using curl

I tested the HTTPS endpoint using curl.

The TLS handshake succeeded, and the application returned HTTP 200 OK.

However, there was an issue: the certificate was self-signed and was not automatically trusted by the client.

I initially used curl's insecure verification option to confirm that the encrypted connection itself worked.

### What does disabling certificate verification actually mean?

Skipping certificate verification does not disable encryption.

The TLS connection can still be encrypted even when the client does not properly authenticate the server certificate.

However, skipping verification leaves the client vulnerable to connecting to an impostor server.

I wanted proper certificate validation, not just an encrypted connection with a blindfold.

---

## 9. Establishing Certificate Trust in curl

I transferred the generated server certificate to the client machine.

Instead of bypassing certificate verification, I explicitly supplied the certificate as a trusted certificate for the curl request.

The next connection succeeded with certificate verification.

The verification result was successful, and the application returned HTTP 200 OK.

This demonstrated an important distinction:

- Encryption protects the communication.
- Certificate validation helps establish the identity of the server.
- A self-signed certificate can be trusted explicitly, but it is not automatically trusted by clients.

---

## 10. Making Brave Trust the Certificate

curl was working, but I also wanted the actual browser to trust the certificate.

I inspected the browser's NSS certificate database and found an existing certificate entry.

I imported the Monopoly certificate as a trusted peer using the NSS certificate-management utility.

The certificate appeared in the database with the `P,,` SSL trust setting.

### What does P,, mean?

NSS uses trust flags to describe how a certificate should be trusted.

`P,,` represents trusted-peer status for SSL.

This was appropriate for our self-signed server certificate with `CA:FALSE`.

We were trusting this specific certificate as a peer, not declaring it a Certificate Authority.

After completely restarting Brave, I accessed the HTTPS application again.

This time, the browser loaded it without a certificate warning.

Browser trust successfully established.

---

## 11. Enabling the Secure Cookie Attribute

Now came the actual cookie configuration change.

I updated the FastAPI session-cookie configuration.

The final cookie configuration used:

| Attribute | Value | Purpose                                                 |
| --------- | ----- | ------------------------------------------------------- |
| HttpOnly  | True  | Prevents JavaScript from directly reading the cookie.   |
| Secure    | True  | Restricts cookie transmission to secure connections.    |
| SameSite  | Lax   | Restricts certain cross-site cookie transmissions.      |
| Max-Age   | 3600  | Sets the browser cookie lifetime to one hour.           |
| Path      | `/`   | Makes the cookie applicable throughout the application. |

The important change was enabling `Secure`.

The browser could now send the session cookie over HTTPS rather than ordinary HTTP.

---

## 12. Testing the Cookie in Brave

I opened the application's login page and authenticated using the lab credentials.

Then I opened Developer Tools and navigated to:

**Application → Storage → Cookies**

I inspected the session cookie.

The following attributes were present:

| Attribute | Observed result |
| --------- | --------------- |
| Secure    | Enabled         |
| HttpOnly  | Enabled         |
| SameSite  | Lax             |
| Path      | `/`             |
| Max-Age   | 3600 seconds    |

All expected attributes were present.

The browser was storing the session cookie with the intended security restrictions.

The actual session token was not included in the evidence.

---

## 13. Testing HttpOnly Through JavaScript

I wanted to verify that JavaScript could not directly read the session cookie.

In the browser console, I evaluated:

`document.cookie`

The session cookie did not appear.

This confirmed that the HttpOnly attribute was working as expected.

### But does HttpOnly stop XSS completely?

Absolutely not.

This is where things get interesting.

HttpOnly prevents JavaScript from directly reading the session cookie through `document.cookie`.

However, malicious JavaScript executing in the same origin may still trigger authenticated requests through the victim's browser.

The browser can automatically attach eligible cookies to same-origin requests.

Therefore:

- HttpOnly helps protect the confidentiality of the cookie.
- It does not eliminate XSS.
- It does not prevent all authenticated actions initiated through malicious JavaScript.

Cookie protection and XSS prevention are separate security problems.

---

## 14. Security Analysis — What Did We Actually Achieve?

Let's separate the protections properly.

| Security mechanism     | What it protects                                                        |
| ---------------------- | ----------------------------------------------------------------------- |
| HTTPS/TLS              | Encrypts communication between the browser and TLS endpoint.            |
| Certificate validation | Helps establish the identity of the server.                             |
| Secure                 | Prevents compliant browsers from sending the cookie over ordinary HTTP. |
| HttpOnly               | Prevents direct JavaScript access to the cookie.                        |
| SameSite               | Restricts certain cross-site cookie transmissions.                      |

### What this setup does NOT guarantee

- Protection against every XSS attack.
- Complete CSRF protection.
- Protection against compromised client devices.
- Protection against stolen session tokens from other sources.
- Protection against server-side session compromise.
- Protection against incorrect TLS or application configuration.

The `SameSite=Lax` attribute is useful, but it does not replace proper CSRF protection.

---

## 15. Evidence Collection

Check out the /evidence folder i have a few observation i didnt add the actusal files but yeah the images of my observation are there

---

## 16. Final Learnings

1. How an unencrypted HTTP connection can expose session cookies.
2. How the Secure cookie attribute restricts browser cookie transmission.
3. How to generate an EC private key using OpenSSL.
4. How to generate and inspect a self-signed X.509 certificate.
5. The difference between a private key, public key, CSR and certificate.
6. The purpose of PEM encoding and certificate chains.
7. How Nginx handles TLS termination.
8. How TLS 1.3 establishes an encrypted connection.
9. The difference between encryption and certificate trust.
10. How to establish explicit certificate trust using curl and NSS.
11. How to inspect browser cookie attributes.
12. How HttpOnly prevents direct JavaScript access to session cookies.
13. Why HttpOnly does not completely prevent authenticated actions initiated through XSS.

---

## Conclusion

We started with a session cookie travelling through an unencrypted HTTP connection.

We captured it, identified the problem, generated an EC private key, created a self-signed X.509 certificate, configured HTTPS, established certificate trust in curl and Brave, and finally enabled the Secure cookie attribute.

We also verified that HttpOnly prevented JavaScript from directly reading the session cookie.

The application now uses HTTPS and issues session cookies with Secure, HttpOnly and SameSite restrictions.

Basically, we went from casually throwing session credentials across an unencrypted connection to enforcing encrypted transport and browser-side cookie protections.

Not bad for one experiment.

**Next investigation: SameSite and CSRF — because apparently securing the cookie doesn't mean we're done finding ways to break the session.**
