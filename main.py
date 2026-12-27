#!/usr/bin/env python3
"""JournalPilot local JSON service and browser launcher."""

import argparse
import datetime as dt
import json
import os
import secrets
import threading
import urllib.error
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from catalog import (
    HOME,
    ROOT,
    download_ranks,
    parse_import,
    read,
    refresh_profile,
    save,
)
from manuscript import parse
from matcher import Engine
from references import identify

VERSION = "2.2.0"
RANKS = HOME / "ranks.json.gz"
CUSTOM = HOME / "custom.json.gz"
UPDATES = HOME / "updates.json.gz"
STATE = HOME / "workspace.json"
STATUSES = ["planned", "sent", "review", "revision", "desk", "rejected", "accepted", "withdrawn"]


def empty():
    return {"stars": [], "history": [], "votes": {}, "drafts": []}


class Workspace:
    def __init__(self):
        self.engine = Engine()
        self.lock = threading.RLock()
        self.sync = threading.Lock()
        self.state = read(STATE, empty())

    def meta(self):
        return dict(
            **self.engine.meta,
            version=VERSION,
            home=str(HOME),
            rollback=RANKS.with_suffix(".previous.gz").exists(),
        )

    def brief_state(self):
        s = self.state
        return dict(
            locale=s.get("locale", "dual"),
            stars=s["stars"],
            votes=s["votes"],
            history=s["history"],
            drafts=[{k: v for k, v in d.items() if k != "doc"} for d in s["drafts"]],
        )

    def persist(self, new):
        save(STATE, new)
        self.state = new
        return self.brief_state()

    def change(self, body):
        with self.lock:
            action = body["action"]
            e = self.engine
            st = {**read(STATE, self.state)}
            jid = body.get("id", "")
            if action in ("star", "vote", "record") and jid not in e.cat:
                raise ValueError("找不到期刊")
            if action == "locale" and body.get("value") in ("zh", "en", "dual"):
                st["locale"] = body["value"]
            elif action == "star":
                st["stars"] = [j for j in st["stars"] if j != jid]
                if body["value"]:
                    st["stars"].insert(0, jid)
            elif action == "vote":
                k = body["topic"] + "|" + jid
                votes = st["votes"].copy()
                if body["value"] in (1, -1):
                    votes[k] = body["value"]
                else:
                    votes.pop(k, None)
                st["votes"] = votes
            elif action == "record":
                if body["status"] not in STATUSES or not body.get("label", "").strip():
                    raise ValueError("请填写稿件代号和投稿状态")
                uid = body.get("uid") or secrets.token_hex(8)
                row = dict(
                    uid=uid,
                    id=jid,
                    name=e.cat[jid]["name"],
                    label=body["label"].strip()[:250],
                    status=body["status"],
                    date=dt.date.fromisoformat(body["date"]).isoformat(),
                    topic=body.get("topic", "")[:24],
                    notes=body.get("notes", "")[:2000],
                )
                st["history"] = [row] + [r for r in st["history"] if r["uid"] != uid]
            elif action == "draft":
                d = body["doc"]
                if not (d["title"] or d["abstract"] or d["keywords"]):
                    raise ValueError("请填写稿件信息")
                if len(json.dumps(d)) > 110000:
                    raise ValueError("稿件过长，无法保存")
                record = dict(
                    uid=secrets.token_hex(8),
                    doc=d,
                    label=(d["title"] or d["abstract"] or d["keywords"])[:200],
                    date=str(dt.date.today()),
                )
                st["drafts"] = [record] + st["drafts"]
            elif action in ("del_history", "del_drafts"):
                key = action[4:]
                st[key] = [r for r in st[key] if r["uid"] != body["uid"]]
            elif action == "clearVotes":
                st["votes"] = {}
            elif action == "erase":
                st = empty()
            else:
                raise ValueError("不支持的操作")
            return self.persist(st)

    def update(self, action, body, raw):
        # Prepare and validate a full new index before committing anything.
        if not self.sync.acquire(blocking=False):
            raise ValueError("有另一项数据更新正在进行")
        try:
            e = self.engine
            ranks, local, updates = e.ranks, e.local, e.updates
            if action in ("ranks", "rollback"):
                path = RANKS
                if action == "rollback":
                    ranks = read(RANKS.with_suffix(".previous.gz"))
                    if not ranks:
                        raise ValueError("还没有备份")
                else:
                    ranks = download_ranks(e.ranks)
                    if ranks.get("revision") == e.ranks.get("revision"):
                        return {
                            "meta": self.meta(),
                            "notice": "上游版本与本机一致，已核对两个分区文件",
                        }
                target = ranks
            elif action == "refresh":
                path = UPDATES
                r = e.cat[body["id"]]
                oid = r.get("oid", "")
                updates = {**updates, oid: refresh_profile(oid, r)}
                target = updates
            elif action in ("import", "preview", "reset"):
                path = CUSTOM
                local = []
                if action != "reset":
                    changes = parse_import(raw, body["ext"], e.aliases)
                    if action == "preview":
                        return {
                            "count": len(changes),
                            "matched": sum(r["ids"][0] in e.aliases for r in changes),
                            "examples": [
                                r.get("name") or e.cat[e.aliases[r["ids"][0]]]["name"]
                                for r in changes[:3]
                            ],
                        }

                    def key(row):
                        issn = row["ids"][0]
                        return e.aliases.get(issn, issn)

                    combined = {key(r): r for r in e.local}
                    for r in changes:
                        combined[key(r)] = r
                    local = list(combined.values())
                target = local
            else:
                raise ValueError("未知数据操作")
            updated = Engine(ranks, local, updates)
            with self.lock:
                save(path, target, backup=path == RANKS)
                self.engine = updated
            return {"meta": self.meta(), "notice": "本地索引已更新"}
        finally:
            self.sync.release()

    def handle(self, action, body, raw=b""):
        e = self.engine
        if action == "references":
            return identify(e, body.get("text", ""))
        if action == "subjects":
            return e.subjects
        if action == "init":
            return {"meta": self.meta(), "state": self.brief_state()}
        if action == "parse":
            try:
                return parse(raw, body["ext"])
            except ValueError:
                raise
            except Exception as err:
                raise ValueError("无法解析，请检查文件格式和加密状态，或粘贴中英文摘要") from err
        if action == "state":
            return self.change(body)
        if action == "draft":
            return next(d["doc"] for d in self.state["drafts"] if d["uid"] == body["uid"])
        if action in ("ranks", "rollback", "refresh", "import", "preview", "reset"):
            return self.update(action, body, raw)
        if action in ("list", "details"):
            doc = body.get("doc")
            ranking = e.rank(doc, self.state) if doc else ({}, {}, {})
            if action == "details":
                return [
                    e.detail(j, ranking, self.state, body.get("domain", ""))
                    for j in body["ids"][:5]
                    if j in e.cat
                ]
            return e.listing(
                body.get("mode", "match"), body.get("filters", {}), ranking, self.state
            )
        raise ValueError("无此功能")


class Handler(BaseHTTPRequestHandler):
    server_version = "JournalPilot"

    def log_message(self, *args):
        pass

    def respond(self, data, status=200, mime="application/json; charset=utf-8"):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
        # Restore blocking writes after the upload timeout. Limit individual writes
        # so large subject indexes also transfer reliably through Winsock.
        self.connection.settimeout(None)
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; base-uri 'none'; form-action 'none'",
        )
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        for pos in range(0, len(data), 32768):
            self.wfile.write(data[pos : pos + 32768])

    def local(self):
        return (
            self.headers.get("Host") == self.server.host
            and self.headers.get("Origin", self.server.origin) == self.server.origin
        )

    def do_GET(self):
        name = urlsplit(self.path).path.lstrip("/") or "index.html"
        types = {
            "html": "text/html",
            "js": "text/javascript",
            "css": "text/css",
            "svg": "image/svg+xml",
            "json": "application/json",
        }
        if not self.local() or name not in (
            "index.html",
            "app.js",
            "style.css",
            "locale.js",
            "bilingual.css",
            "symbols.svg",
            "plane.svg",
            "logo.svg",
            "examples.json",
        ):
            return self.respond({}, 404)
        self.respond(
            (ROOT / "ui" / name).read_bytes(), 200, types[name.split(".")[-1]] + "; charset=utf-8"
        )

    def do_POST(self):
        if not self.local() or not secrets.compare_digest(
            self.headers.get("X-Pilot-Key", "").encode(), self.server.token.encode()
        ):
            return self.respond({"error": "本地会话已失效，请重新打开应用"}, 403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size <= 0 or size > 25 * 1024 * 1024:
                raise ValueError("请使用 25 MB 以内的文件")
            action = urlsplit(self.path).path.split("/")[-1]
            self.connection.settimeout(45)
            raw = self.rfile.read(size)
            if len(raw) != size:
                raise ValueError("文件不完整，请重新选择文件")
            if action in ("parse", "preview", "import"):
                body = {"ext": self.headers.get("X-File-Type", "").lower()}
            else:
                if size > 512000:
                    raise ValueError("输入篇幅超出限制")
                body = json.loads(raw)
                if not isinstance(body, dict):
                    raise ValueError("请检查输入格式")
            result = self.server.workspace.handle(action, body, raw)
            self.respond(result)
        except (ConnectionError, BrokenPipeError):
            return
        except urllib.error.HTTPError as err:
            self.respond(
                {"error": f"数据源返回 HTTP {err.code}，已保留本地数据。稍后可重试或导入表格"}, 400
            )
        except (urllib.error.URLError, TimeoutError):
            self.respond({"error": "数据源暂时无法连接，仍可继续使用本地数据"}, 400)
        except (ValueError, UnicodeError) as err:
            self.respond({"error": str(err)[:210] or "请检查输入格式"}, 400)
        except Exception as err:
            self.respond(
                {"error": "操作失败，未改动原始文件。请核对输入或重试 · " + type(err).__name__}, 400
            )


def main():
    ap = argparse.ArgumentParser(description="刊向 · JournalPilot bilingual journal finder")
    ap.add_argument("--port", default=0, type=int)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--parent", type=int)
    ap.add_argument("--desktop", action="store_true", help="Windows portable launcher")
    args = ap.parse_args()
    if args.desktop:
        if not args.no_browser:
            print(f"刊向 · JournalPilot {VERSION}   正在加载本机期刊库 / Loading local index…", flush=True)
        os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    server.host = "127.0.0.1:" + str(server.server_address[1])
    server.origin = "http://" + server.host
    server.token = secrets.token_urlsafe(32)
    server.workspace = Workspace()
    url = server.origin + "/#" + server.token
    if args.desktop:

        def reopen():
            try:
                if webbrowser.open(url):
                    return
            except (OSError, webbrowser.Error):
                pass
            print("请复制到浏览器，勿分享 / Open privately in a browser", url, flush=True)

        if args.no_browser:
            print(url, flush=True)
        else:
            if server.workspace.engine.semantic:
                print("语义与关键词 / Semantic + keyword matching")
            else:
                print(
                    "当前仅关键词匹配 / Keyword mode. See START.txt for the Microsoft VC++ x64 runtime."
                )
            print(
                "输入 R 再按回车重新打开，直接按回车退出 / R + Enter to reopen. Enter to quit.",
                flush=True,
            )
            reopen()

        def console():
            try:
                while input().strip().lower() == "r":
                    if not args.no_browser:
                        reopen()
            except (EOFError, OSError):
                pass
            finally:
                server.shutdown()

        threading.Thread(target=console, daemon=True).start()
    else:
        print(url, flush=True)
        if not args.no_browser:
            webbrowser.open(url)
    if args.parent:

        def monitor():
            while os.getppid() == args.parent:
                threading.Event().wait(1.5)
            server.shutdown()

        threading.Thread(target=monitor, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
