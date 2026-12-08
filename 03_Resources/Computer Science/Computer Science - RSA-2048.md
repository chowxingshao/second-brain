---
created: 2026-12-08
tags: [resource, computer-science, cryptography, security, rsa, jwt]
status: reference
---

# Computer Science - RSA-2048

RSA (Rivest–Shamir–Adleman, 1977) is a public-key algorithm for encryption and digital signatures. Its security rests on one assumption: multiplying two large primes is easy, recovering them from the product is not.

Related: [[Computer Science]] · [[Computer Science - P vs NP]] · [[Post-Quantum Cryptography]] · [[JWT]]

## Keys

- **Public key**: shared openly; encrypts or verifies signatures.
- **Private key**: kept secret; decrypts or creates signatures.

"2048" is the length of the modulus in bits (about 617 decimal digits), not a password length.

```mermaid
flowchart LR
    A[Plaintext] --> B[Encrypt with public key] --> C[Ciphertext] --> D[Decrypt with private key] --> E[Plaintext]
```

## The mathematics

Start with two large, independently generated primes p and q, about 1024 bits each.

1. N = p × q
2. φ(N) = (p − 1)(q − 1)
3. Pick public exponent e coprime to φ(N), usually 65537.
4. Compute private exponent d with ed ≡ 1 (mod φ(N)).

Public key: (N, e). Private key: d, usually stored with p and q for faster computation.

### Toy example

| Quantity | Value |
|---|---:|
| p | 61 |
| q | 53 |
| N | 3233 |
| φ(N) | 3120 |
| e | 17 |
| d | 2753 |

Message m = 65 encrypts to c = 65^17 mod 3233 = 2790, and 2790^2753 mod 3233 = 65.

> [!warning] Textbook RSA is insecure
> The toy shows the maths only. Real systems use vetted libraries with padding schemes: RSA-OAEP for encryption, RSA-PSS for signatures.

## Why factoring is hard

17 × 23 = 391 is instant. Given only 391, the factors have to be searched for. Trial division tries candidates up to √N:

```python
from math import isqrt

def factorize(n):
    for i in range(2, isqrt(n) + 1):
        if n % i == 0:
            return i, n // i
    return None
```

- Rearranging N = pq to p = N/q does not help: q is also unknown.
- √N is a search bound, not the answer.
- Unique factorisation guarantees the factors exist, not that they are easy to find.
- For a b-bit input, trial division needs up to O(2^(b/2)) tests: exponential in the input length.

| Modulus | Modulus digits | Digits per prime |
|---|---:|---:|
| 1024 bits | 309 | 155 |
| 2048 bits | 617 | 309 |
| 4096 bits | 1234 | 617 |

Scale illustration: 10^308 candidates at 10^12 tests per second takes about 3.17 × 10^288 years. That is brute force, not the best attack.

The **General Number Field Sieve** (GNFS) is the best general classical method and is subexponential. It is still not practical against properly generated RSA-2048 keys. Nobody has proven efficient classical factoring impossible.

## What "AI cracked RSA" would have to mean

A real break is a new mathematical shortcut, not faster guessing.

```mermaid
flowchart TD
    A[Public RSA modulus] --> B[Hypothetical new factoring algorithm]
    B --> C[Recover p and q] --> D[Derive private exponent] --> E[Compromise the key]
```

Keep these apart:

1. Factoring a small demonstration number.
2. Exploiting a weak implementation or badly generated key.
3. A theoretical complexity improvement.
4. Practically factoring independently generated RSA-2048 moduli.

Only the fourth, reproduced independently on representative keys, is a general practical break.

> [!note] Status, 2026-12-08
> Rumours of an AI-driven RSA-2048 break were circulating when I wrote this. I did not verify the timeline. Treat the claim as unconfirmed.

## What a factoring break would compromise

| System | Effect |
|---|---|
| HTTPS certificates | Impersonation with compromised RSA signing keys |
| RS256 JWTs | Forged tokens |
| Software updates | Forged RSA signatures |
| Legacy RSA key transport | Decryption of recorded traffic |
| Signed documents | Forged RSA signatures |

Not directly broken: AES, SHA-256, bcrypt, elliptic-curve cryptography. TLS with ephemeral key exchange has **forward secrecy**: a recovered RSA signing key does not decrypt past sessions.

## Software engineering implications

Typical RS256 setup: a central auth API signs JWTs with the private key; other APIs verify with the public key.

```mermaid
flowchart TD
    A[Central Auth API] -->|Signs JWT| B[Access token]
    B --> C[Service API A]
    B --> D[Service API B]
```

If the private key is recovered, signature checks cannot tell real tokens from forged ones. Extra authorization checks limit damage but do not restore trust in the key.

My own projects today: [[cloudverification-api]] and [[Despatch Management]] sign JWTs with **HS256** (one shared symmetric key), not RSA. An RSA factoring break does not touch them directly. Their real exposure is that the shared key is committed to git. See [[Despatch Management - Cloud Verification Integration#Shared signing key]].

Design for crypto-agility either way:

- configurable list of approved algorithms
- key rotation and trusted key distribution
- strict issuer, audience and algorithm validation
- short token lifetimes
- an incident response plan
- no custom cryptography

## Quantum computing

- **Shor's algorithm** factors integers in polynomial time on a large fault-tolerant quantum computer. No such machine is known to be capable of attacking RSA-2048 today.
- Post-quantum standards: **ML-KEM** (key establishment, FIPS 203), **ML-DSA** (FIPS 204) and **SLH-DSA** (FIPS 205) for signatures. They resist known quantum attacks; they are not guaranteed against every future discovery.

## Relationship to P vs NP

If P = NP, polynomial-time classical factoring exists. The reverse does not follow: factoring is not known to be NP-complete. A polynomial algorithm may also be too slow to use. Details in [[Computer Science - P vs NP#Relationship to factoring and RSA]].

## Sources

- NIST FIPS 203, 204, 205: https://csrc.nist.gov/projects/post-quantum-cryptography
- RFC 8017, PKCS #1 (RSA): https://www.rfc-editor.org/rfc/rfc8017
