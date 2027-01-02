"""Faux YouTube : bonne chaîne, mauvaise chaîne, coupure sans doublon, vidéo déjà en ligne."""
import json, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from usine import chaines, youtube_direct as Y


@pytest.fixture
def faux(monkeypatch):
    E = {"url": "@WeirdTuesday-i4k", "recu": b"", "creations": 0, "coupe": False, "fiche": None, "deja": []}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def rep(self, c, j=None, **h):
            b = json.dumps(j or {}).encode(); self.send_response(c)
            for k, v in h.items(): self.send_header(k, v)
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        def lire(self): return self.rfile.read(int(self.headers.get("Content-Length") or 0))
        def do_GET(self):
            if "playlistItems" in self.path:
                return self.rep(404) if E["deja"] is None else self.rep(200, {"items": [{"snippet": {"title": t, "resourceId": {"videoId": "vieux"}}} for t in E["deja"]]})
            if "/videos" in self.path: return self.rep(200, {"items": [{"id": "vieux", "contentDetails": {"duration": E.get("duree", "PT50S")}}]})
            self.rep(200, {"items": [{"id": "UC1", "snippet": {"customUrl": E["url"]}, "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]})
        def do_POST(self):
            b = self.lire()
            if "thumbnails" in self.path: return self.rep(403, {"error": {"errors": [{"reason": "forbidden"}]}})
            E["creations"] += 1; E["fiche"] = json.loads(b); self.rep(200, Location=f"{base}/session")
        def do_PUT(self):
            b, r = self.lire(), self.headers["Content-Range"]
            n = int(r.rsplit("/", 1)[1])
            if E["coupe"] and b: E["coupe"] = False; E["recu"] = b[:1000]; return self.rep(503)
            if b: assert int(r.split()[1].split("-")[0]) == len(E["recu"]); E["recu"] += b
            if len(E["recu"]) == n: return self.rep(200, {"id": "abc", "snippet": {"channelId": "UC1"}})
            self.rep(308, Range=f"bytes=0-{len(E['recu']) - 1}")
    s = ThreadingHTTPServer(("127.0.0.1", 0), H); base = f"http://127.0.0.1:{s.server_port}"
    threading.Thread(target=s.serve_forever, daemon=True).start()
    monkeypatch.setenv("NO_PROXY", "127.0.0.1"); monkeypatch.setenv("no_proxy", "127.0.0.1")
    for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_PANCAKE"): monkeypatch.setenv(k, "x")
    monkeypatch.delenv("YT_REFRESH_POMPON", raising=False)
    monkeypatch.setattr(Y, "API", base); monkeypatch.setattr(Y, "ENVOI", base)
    monkeypatch.setattr(Y, "_jeton", lambda c: "t"); monkeypatch.setattr(Y.time, "sleep", lambda s: None)
    yield E
    s.shutdown()


def envoi(tmp_path, titre="Le titre"):
    v, m = tmp_path / "v.mp4", tmp_path / "m.jpg"; v.write_bytes(bytes(range(256)) * 20); m.write_bytes(b"j")
    return v, Y.poster("pancake", v, titre, "D", "2027-01-05T20:00:00+01:00", ["a"], m)


@pytest.mark.parametrize("coupe,deja", [(False, ["autre"]), (True, None)])
def test_envoi(faux, tmp_path, coupe, deja):
    faux.update(coupe=coupe, deja=deja)
    v, r = envoi(tmp_path)
    assert faux["recu"] == v.read_bytes() and faux["creations"] == 1 and r["miniature"] is False
    assert faux["fiche"]["status"]["publishAt"].startswith("2027-01-05T19:00:00") and faux["fiche"]["status"]["privacyStatus"] == "private"


def test_deja_en_ligne(faux, tmp_path):
    faux["deja"] = ["x", "LE TITRE !"]
    with pytest.raises(Y.YoutubeError, match="vieux"): envoi(tmp_path)
    assert faux["creations"] == 0


def test_mauvaise_chaine(faux, tmp_path):
    faux["url"] = "@cestlepomponfr"
    with pytest.raises(chaines.MauvaiseChaine): envoi(tmp_path)
    assert faux["creations"] == 0


def test_pas_reliee(faux):
    assert Y.pret("pancake") and not Y.pret("pompon") and not Y.pret("mirabilium")


def test_deja_titre_change():
    L = [{"id": "a", "titre": "What If Your Reflexes Got 1% Faster Every Day? #animation", "court": True}, {"id": "b", "titre": "What if high-fives swapped your lives #funny", "court": True}]
    assert Y.deja("What If Your Reflexes Got 1% Faster Every Day?", False, L) is None          # l'extrait n'empêche pas le film
    assert Y.deja("What If Your Reflexes Got 1% Faster Every Day?", True, L) == "a" and Y.deja("In This Town, High Fives Swapped Your Lives", True, L) == "b"
    assert Y.deja("Dans cette ville, ne dis JAMAIS au revoir", True, L) is None
