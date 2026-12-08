"""
test_server.py — automated test for the ChatLink server.
Run with the server already running: python test_server.py
"""
import socket, json, time, sys

HOST = "127.0.0.1"
PORT = 5000
PASS = True


def make_conn():
    s = socket.socket()
    s.connect((HOST, PORT))
    s.settimeout(2)
    return s


def send(s, payload):
    s.sendall((json.dumps(payload) + "\n").encode())


def recv(s):
    buf = ""
    try:
        while True:
            chunk = s.recv(4096).decode()
            if not chunk:
                break
            buf += chunk
            if "\n" in buf:
                break
    except socket.timeout:
        pass
    lines = [l.strip() for l in buf.splitlines() if l.strip()]
    return [json.loads(l) for l in lines]


def check(label, cond):
    global PASS
    status = "PASS" if cond else "FAIL"
    if not cond:
        PASS = False
    print(f"  [{status}] {label}")


print("\n=== ChatLink Server Tests ===\n")

# ── Test 1: Register new user ─────────────────────────────────────────────────
s1 = make_conn()
send(s1, {"type": "register", "username": "alice_test", "password": "pw1234"})
time.sleep(0.4)
r = recv(s1)
check("Register new user → register_ok", any(m.get("type") == "register_ok" for m in r))

# ── Test 2: Duplicate registration ───────────────────────────────────────────
send(s1, {"type": "register", "username": "alice_test", "password": "pw1234"})
time.sleep(0.4)
r = recv(s1)
check("Duplicate register → error", any(m.get("type") == "error" for m in r))
s1.close()

# ── Test 3: Login correct ─────────────────────────────────────────────────────
s2 = make_conn()
send(s2, {"type": "login", "username": "alice_test", "password": "pw1234"})
time.sleep(0.4)
r = recv(s2)
check("Login correct → login_ok", any(m.get("type") == "login_ok" for m in r))

# ── Test 4: Login wrong password ──────────────────────────────────────────────
s3 = make_conn()
send(s3, {"type": "login", "username": "alice_test", "password": "wrong"})
time.sleep(0.4)
r = recv(s3)
check("Login wrong password → error", any(m.get("type") == "error" for m in r))
s3.close()

# ── Test 5: Private message delivery ─────────────────────────────────────────
# Register bob
s4 = make_conn()
send(s4, {"type": "register", "username": "bob_test", "password": "pw5678"})
time.sleep(0.3)
recv(s4)
send(s4, {"type": "login", "username": "bob_test", "password": "pw5678"})
time.sleep(0.4)
recv(s4)  # login_ok + users

# alice sends to bob
send(s2, {"type": "private", "to": "bob_test", "text": "Hello Bob!"})
time.sleep(0.5)
r = recv(s4)
check(
    "Private message delivered to online user",
    any(m.get("type") == "private" and m.get("text") == "Hello Bob!" for m in r)
)

# ── Test 6: Offline message storage ──────────────────────────────────────────
s4.close()  # bob goes offline
time.sleep(0.3)
send(s2, {"type": "private", "to": "bob_test", "text": "Offline msg"})
time.sleep(0.4)
r = recv(s2)
check("Sender notified when receiver offline", any(m.get("type") == "offline" for m in r))

# ── Test 7: Offline message delivered on reconnect ───────────────────────────
s5 = make_conn()
send(s5, {"type": "login", "username": "bob_test", "password": "pw5678"})
time.sleep(0.6)
r = recv(s5)
check(
    "Offline message delivered on reconnect",
    any(m.get("type") == "private" and m.get("text") == "Offline msg" for m in r)
)

s2.close()
s5.close()

print(f"\n{'All tests passed!' if PASS else 'Some tests FAILED.'}\n")
sys.exit(0 if PASS else 1)
