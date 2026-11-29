
import os
import time
import secrets
import platform
from datetime import date, datetime

import psycopg
from psycopg.rows import dict_row
from flask import (
    Flask, request, redirect, render_template_string,
    session, flash, jsonify
)

app = Flask(__name__)

# ==================== 环境变量 ====================

SECRET_KEY = os.environ.get("SECRET_KEY")
DB_URL = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

if not SECRET_KEY:
    raise RuntimeError("Missing SECRET_KEY environment variable")

app.secret_key = SECRET_KEY

START = time.time()


# ==================== PostgreSQL 数据库 ====================

def db():
    if not DB_URL:
        raise RuntimeError(
            "Missing DATABASE_URL or POSTGRES_URL. "
            "Please configure it in Vercel Environment Variables."
        )

    return psycopg.connect(
        DB_URL,
        row_factory=dict_row,
        connect_timeout=10
    )


def init_db():
    """初始化 PostgreSQL 数据表，不使用本地 SQLite 文件。"""

    with db() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id BIGSERIAL PRIMARY KEY,
                name VARCHAR(40) NOT NULL,
                content VARCHAR(1000) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                likes INTEGER NOT NULL DEFAULT 0
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS site_stats (
                id INTEGER PRIMARY KEY CHECK(id=1),
                visits BIGINT NOT NULL DEFAULT 0
            )
        """)

        c.execute("""
            INSERT INTO site_stats(id, visits)
            VALUES(1, 0)
            ON CONFLICT(id) DO NOTHING
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS daily_visits (
                visit_date DATE PRIMARY KEY,
                visits BIGINT NOT NULL DEFAULT 0
            )
        """)


# ==================== 安全验证 ====================

def csrf():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)

    return session["_csrf"]


def csrf_ok():
    value = request.form.get("_csrf", "")
    saved = session.get("_csrf", "")

    return bool(
        value and saved and
        secrets.compare_digest(value, saved)
    )


def is_admin():
    return bool(session.get("admin"))


@app.context_processor
def inject():
    return {
        "csrf": csrf(),
        "admin": is_admin()
    }


# ==================== 页面样式 ====================

STYLE = """
body {
    margin: 0;
    background:
        radial-gradient(ellipse at 15% 0%, #1b3154, transparent 42%),
        #080d18;
    color: #edf3ff;
    font-family: Arial, 'Microsoft YaHei', sans-serif;
}

.wrap {
    max-width: 1050px;
    margin: auto;
    padding: 25px 18px;
}

a {
    color: #83adff;
    text-decoration: none;
}

.hero, .panel, .stat, .msg {
    background: #111b2c;
    border: 1px solid #293954;
    border-radius: 16px;
    padding: 18px;
}

.hero {
    padding: 30px;
    background: linear-gradient(130deg, #192d4b, #101a2b);
}

.green {
    color: #55e6a5;
}

.stats {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
    margin: 15px 0;
}

.stat strong {
    display: block;
    font-size: 25px;
    margin-top: 7px;
}

.muted {
    color: #9aabc5;
}

.layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 300px;
    gap: 15px;
}

.msg {
    margin: 0 0 12px;
}

.head {
    display: flex;
    justify-content: space-between;
    color: #9aabc5;
    font-size: 12px;
}

.content {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    line-height: 1.7;
    margin: 12px 0;
}

input, textarea {
    box-sizing: border-box;
    width: 100%;
    padding: 12px;
    border-radius: 9px;
    border: 1px solid #30415e;
    background: #0a1322;
    color: white;
    margin: 6px 0 12px;
}

textarea {
    min-height: 100px;
}

button, .btn {
    border: 0;
    border-radius: 9px;
    background: #55e6a5;
    color: #062016;
    padding: 10px 14px;
    font-weight: bold;
    cursor: pointer;
}

button:disabled {
    opacity: .5;
    cursor: not-allowed;
}

.secondary {
    background: #273955;
    color: white;
}

.like {
    background: #273955;
    color: #ff9eb0;
}

.flash {
    background: #263955;
    padding: 10px;
    border-radius: 9px;
    margin: 12px 0;
}

.row {
    display: flex;
    justify-content: space-between;
    padding: 9px 0;
    border-bottom: 1px solid #293954;
    font-size: 13px;
}

.tools {
    display: flex;
    gap: 10px;
    align-items: center;
}

.tools form {
    display: flex;
    flex: 1;
    gap: 7px;
}

.pager {
    text-align: center;
    margin: 18px;
}

.nav {
    display: flex;
    gap: 14px;
    align-items: center;
    justify-content: flex-end;
}

@media(max-width:720px) {
    .stats {
        grid-template-columns: repeat(2, 1fr);
    }

    .layout {
        grid-template-columns: 1fr;
    }

    .hero {
        padding: 20px;
    }
}
"""


# ==================== 首页模板 ====================

PAGE = r'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Belmo 留言板</title>
<style>''' + STYLE + r'''</style>
</head>

<body>
<div class="wrap">

<header style="display:flex;justify-content:space-between;align-items:center">
    <b style="font-size:23px">BELMO<span class="green">.</span></b>

    <nav class="nav">
        <a href="/">首页</a>

        {% if admin %}
        <form method="post" action="/logout">
            <input type="hidden" name="_csrf" value="{{csrf}}">
            <button class="secondary">退出</button>
        </form>
        {% else %}
        <a href="/login">管理员</a>
        {% endif %}
    </nav>
</header>

<section class="hero">
    <div class="green">PERSONAL SPACE · ONLINE</div>
    <h1>欢迎来到我的留言空间</h1>
    <p class="muted">
        一个轻量、简洁的个人展示与留言板。
        留下你的想法，让每一次交流都有迹可循。
    </p>
</section>

{% with xs=get_flashed_messages() %}
{% for x in xs %}
<div class="flash">{{x}}</div>
{% endfor %}
{% endwith %}

<section class="stats">
    <div class="stat">
        累计访问
        <strong>{{stats.visits}}</strong>
    </div>

    <div class="stat">
        今日访问
        <strong>{{stats.today}}</strong>
    </div>

    <div class="stat">
        留言数量
        <strong>{{stats.count}}</strong>
    </div>

    <div class="stat">
        获得点赞
        <strong>{{stats.likes}}</strong>
    </div>
</section>

<div class="layout">

<main>

<div class="tools">
    <h2>最新留言</h2>

    <form method="get">
        <input name="q" value="{{q}}" placeholder="搜索昵称或留言">
        <button>搜索</button>
    </form>
</div>

{% for m in messages %}

<article class="msg">

    <div class="head">
        <b style="color:white">{{m.name}}</b>
        <span>{{m.created_at.strftime('%Y-%m-%d %H:%M')}}</span>
    </div>

    <div class="content">{{m.content}}</div>

    <div style="display:flex;justify-content:space-between">

        <span class="muted">#{{m.id}}</span>

        <div style="display:flex;gap:7px">

            <form method="post" action="/like/{{m.id}}">
                <input type="hidden" name="_csrf" value="{{csrf}}">
                <button class="like"
                    {% if m.id|string in liked %}disabled{% endif %}>
                    ♥ {{m.likes}}
                </button>
            </form>

            {% if admin %}
            <form method="post" action="/delete/{{m.id}}">
                <input type="hidden" name="_csrf" value="{{csrf}}">
                <button class="secondary">删除</button>
            </form>
            {% endif %}

        </div>
    </div>

</article>

{% else %}

<div class="panel muted">暂无留言，来写下第一条吧。</div>

{% endfor %}

{% if pages>1 %}

<div class="pager">

    {% if page>1 %}
    <a class="btn secondary"
       href="/?page={{page-1}}&q={{q|urlencode}}">
       上一页
    </a>
    {% endif %}

    第 {{page}} / {{pages}} 页

    {% if page<pages %}
    <a class="btn secondary"
       href="/?page={{page+1}}&q={{q|urlencode}}">
       下一页
    </a>
    {% endif %}

</div>

{% endif %}

</main>

<aside>

<div class="panel">

    <h2>写下你的留言</h2>

    <form method="post" action="/add">

        <input type="hidden" name="_csrf" value="{{csrf}}">

        <label>昵称</label>
        <input name="name" maxlength="40"
               required placeholder="怎么称呼你？">

        <label>留言内容</label>
        <textarea name="content" maxlength="1000"
                  required placeholder="说点什么……"></textarea>

        <button style="width:100%">发布留言</button>

    </form>

</div>

<div class="panel" style="margin-top:13px">

    <h2>运行信息</h2>

    <div class="row">
        <span>运行平台</span>
        <b>Vercel</b>
    </div>

    <div class="row">
        <span>Python</span>
        <b>{{server.python}}</b>
    </div>

    <div class="row">
        <span>系统</span>
        <b>{{server.system}}</b>
    </div>

    <div class="row">
        <span>CPU 核心</span>
        <b>{{server.cpu}}</b>
    </div>

    <div class="row">
        <span>实例运行</span>
        <b>{{server.uptime}} 秒</b>
    </div>

    <div class="row">
        <span>状态</span>
        <b class="green">正常</b>
    </div>

</div>

</aside>

</div>
</div>
</body>
</html>'''


# ==================== 管理员登录模板 ====================

LOGIN = r'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>管理员登录</title>
<style>''' + STYLE + r'''</style>
</head>

<body>

<div class="wrap" style="max-width:460px">

<div class="panel">

    <h1>管理员登录</h1>

    {% with xs=get_flashed_messages() %}
    {% for x in xs %}
    <div class="flash">{{x}}</div>
    {% endfor %}
    {% endwith %}

    <form method="post">

        <input type="hidden" name="_csrf" value="{{csrf}}">

        <input type="password" name="password"
               required placeholder="管理员密码">

        <button style="width:100%">登录</button>

    </form>

    <p><a href="/">返回首页</a></p>

</div>
</div>
</body>
</html>'''


# ==================== 首页 ====================

@app.get("/")
def home():
    try:
        init_db()

        page = max(1, request.args.get("page", 1, type=int))
        q = (request.args.get("q") or "").strip()[:100]

        with db() as c:

            c.execute("""
                UPDATE site_stats
                SET visits = visits + 1
                WHERE id = 1
            """)

            c.execute("""
                INSERT INTO daily_visits(visit_date, visits)
                VALUES(%s, 1)
                ON CONFLICT(visit_date)
                DO UPDATE SET visits = daily_visits.visits + 1
            """, (date.today(),))

            s = c.execute("""
                SELECT
                    visits,
                    COALESCE(
                        (SELECT visits FROM daily_visits
                         WHERE visit_date = CURRENT_DATE), 0
                    ) AS today,
                    (SELECT COUNT(*) FROM messages) AS count,
                    (SELECT COALESCE(SUM(likes), 0)
                     FROM messages) AS likes
                FROM site_stats
                WHERE id = 1
            """).fetchone()

            where = (
                "WHERE name ILIKE %s OR content ILIKE %s"
                if q else ""
            )

            args = (f"%{q}%", f"%{q}%") if q else ()

            total = c.execute(
                f"SELECT COUNT(*) AS n FROM messages {where}",
                args
            ).fetchone()["n"]

            pages = max(1, (total + 9) // 10)
            page = min(page, pages)

            rows = c.execute(
                f"""
                SELECT * FROM messages
                {where}
                ORDER BY id DESC
                LIMIT 10 OFFSET %s
                """,
                (*args, (page - 1) * 10)
            ).fetchall()

        server = {
            "python": platform.python_version(),
            "system": platform.system(),
            "cpu": os.cpu_count() or 1,
            "uptime": int(time.time() - START)
        }

        return render_template_string(
            PAGE,
            stats=s,
            messages=rows,
            q=q,
            page=page,
            pages=pages,
            liked=session.get("liked", []),
            server=server,
            year=datetime.now().year
        )

    except Exception:
        app.logger.exception("Home page error")

        return (
            "网站暂时无法访问，请检查 Vercel 环境变量和 PostgreSQL 数据库连接。",
            500
        )


# ==================== 发布留言 ====================

@app.post("/add")
def add():

    if not csrf_ok():
        flash("页面已过期，请刷新后重试。")
        return redirect("/")

    name = (request.form.get("name") or "").strip()[:40]
    content = (request.form.get("content") or "").strip()[:1000]

    if not name or not content:
        flash("昵称和留言内容不能为空。")
        return redirect("/")

    try:
        init_db()

        with db() as c:
            c.execute(
                "INSERT INTO messages(name, content) VALUES(%s, %s)",
                (name, content)
            )

        flash("留言发布成功！")

    except Exception:
        app.logger.exception("Add message error")
        flash("留言发布失败，请稍后重试。")

    return redirect("/")


# ==================== 点赞 ====================

@app.post("/like/<int:mid>")
def like(mid):

    if not csrf_ok():
        return redirect("/")

    liked = session.get("liked", [])

    if str(mid) not in liked:

        try:
            with db() as c:
                c.execute(
                    """
                    UPDATE messages
                    SET likes = likes + 1
                    WHERE id = %s
                    """,
                    (mid,)
                )

            session["liked"] = (liked + [str(mid)])[-100:]

        except Exception:
            app.logger.exception("Like error")

    return redirect(request.referrer or "/")


# ==================== 管理员登录 ====================

@app.route("/login", methods=["GET", "POST"])
def login():

    if not ADMIN_PASSWORD:
        return "请在 Vercel 环境变量中设置 ADMIN_PASSWORD。", 503

    if request.method == "POST":

        if (
            csrf_ok()
            and secrets.compare_digest(
                request.form.get("password", ""),
                ADMIN_PASSWORD
            )
        ):
            session.clear()
            session["admin"] = True
            return redirect("/")

        flash("密码错误或页面已过期。")

    return render_template_string(LOGIN)


# ==================== 管理员退出 ====================

@app.post("/logout")
def logout():

    if csrf_ok():
        session.clear()

    return redirect("/")


# ==================== 删除留言 ====================

@app.post("/delete/<int:mid>")
def delete(mid):

    if not is_admin():
        return redirect("/login")

    if not csrf_ok():
        return redirect("/")

    try:
        with db() as c:
            c.execute(
                "DELETE FROM messages WHERE id = %s",
                (mid,)
            )

        flash("留言已删除。")

    except Exception:
        app.logger.exception("Delete message error")
        flash("删除失败，请稍后重试。")

    return redirect("/")


# ==================== 管理员入口 ====================

@app.get("/admin")
def admin():
    return redirect("/" if is_admin() else "/login")


# ==================== 健康检查 ====================

@app.get("/health")
def health():

    try:
        init_db()

        with db() as c:
            c.execute("SELECT 1")

        return jsonify(
            status="ok",
            database="connected"
        )

    except Exception:
        app.logger.exception("Health check error")

        return jsonify(
            status="error",
            message="Database connection failed"
        ), 500


# ==================== 服务器信息 API ====================

@app.get("/api/server")
def api_server():

    return jsonify(
        status="ok",
        platform="Vercel",
        python=platform.python_version(),
        system=platform.system(),
        cpu=os.cpu_count() or 1,
        uptime_seconds=int(time.time() - START)
    )


# ==================== 本地运行入口 ====================

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
    )
