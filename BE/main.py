import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pymysql

def get_db_connection():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 3306)),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", "password"),
        database=os.getenv("DB_NAME", "board_db"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 서버 시작 시 테이블 자동 생성
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(200) NOT NULL,
                content TEXT NOT NULL,
                author VARCHAR(50) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
    conn.close()
    yield

app = FastAPI(lifespan=lifespan)

# 프론트엔드 분리 환경에서의 CORS 허용
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class PostCreate(BaseModel):
    title: str
    content: str
    author: str

class PostUpdate(BaseModel):
    title: str
    content: str

# 1. 게시글 목록 조회 (Read)
@app.get("/api/posts")
def list_posts():
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT * FROM posts ORDER BY id DESC")
        rows = cursor.fetchall()
    conn.close()
    return rows

# 2. 게시글 작성 (Create)
@app.post("/api/posts")
def create_post(post: PostCreate):
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute(
            "INSERT INTO posts (title, content, author) VALUES (%s, %s, %s)",
            (post.title, post.content, post.author),
        )
    conn.close()
    return {"message": "created"}

# 3. 게시글 수정 (Update)
@app.put("/api/posts/{post_id}")
def update_post(post_id: int, post: PostUpdate):
    conn = get_db_connection()
    with conn.cursor() as cursor:
        affected = cursor.execute(
            "UPDATE posts SET title=%s, content=%s WHERE id=%s",
            (post.title, post.content, post_id),
        )
    conn.close()
    if affected == 0:
        raise HTTPException(status_code=404, detail="Post not found")
    return {"message": "updated"}

# 4. 게시글 삭제 (Delete)
@app.delete("/api/posts/{post_id}")
def delete_post(post_id: int):
    conn = get_db_connection()
    with conn.cursor() as cursor:
        affected = cursor.execute("DELETE FROM posts WHERE id=%s", (post_id,))
    conn.close()
    if affected == 0:
        raise HTTPException(status_code=404, detail="Post not found")
    return {"message": "deleted"}