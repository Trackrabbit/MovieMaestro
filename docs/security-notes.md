# Auth attack transcripts

Run against the local dev server. Tokens are not stored in this file.

## Attack 1: wrong password

```
$ curl -i -X POST http://127.0.0.1:5000/auth/login -H 'Content-Type: application/json' -d '{"username":"usera2","password":"definitely-wrong"}'
HTTP/1.1 401 UNAUTHORIZED
Server: Werkzeug/3.1.9 Python/3.11.18
Date: Mon, 14 Dec 2026 13:36:24 GMT
Content-Type: application/json
Content-Length: 102
Connection: close

{
  "error": {
    "code": "INVALID_CREDENTIALS",
    "message": "Invalid username or password"
  }
}

```

## Attack 2: non-admin calls admin-ping

```
$ curl -i http://127.0.0.1:5000/auth/admin-ping -H 'Authorization: Bearer $TOKEN_USER'
HTTP/1.1 403 FORBIDDEN
Server: Werkzeug/3.1.9 Python/3.11.18
Date: Mon, 14 Dec 2026 13:36:24 GMT
Content-Type: application/json
Content-Length: 85
Connection: close

{
  "error": {
    "code": "FORBIDDEN",
    "message": "Admin access required"
  }
}

```

## Attack 3: no token on a protected route

```
$ curl -i http://127.0.0.1:5000/auth/me
HTTP/1.1 401 UNAUTHORIZED
Server: Werkzeug/3.1.9 Python/3.11.18
Date: Mon, 14 Dec 2026 13:36:24 GMT
Content-Type: application/json
Content-Length: 91
Connection: close

{
  "error": {
    "code": "UNAUTHORIZED",
    "message": "Missing or invalid token"
  }
}

```

## Attack 4: fake token on a protected route

```
$ curl -i http://127.0.0.1:5000/auth/me -H 'Authorization: Bearer not-a-real-token'
HTTP/1.1 401 UNAUTHORIZED
Server: Werkzeug/3.1.9 Python/3.11.18
Date: Mon, 14 Dec 2026 13:36:24 GMT
Content-Type: application/json
Content-Length: 91
Connection: close

{
  "error": {
    "code": "UNAUTHORIZED",
    "message": "Missing or invalid token"
  }
}

```

