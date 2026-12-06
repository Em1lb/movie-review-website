import db

def add_comment(review_id, user_id, content):
    sql = """INSERT INTO comments (review_id, user_id, content, sent_at)
             VALUES (?, ?, ?, datetime('now', 'localtime'))"""
    db.execute(sql, [review_id, user_id, content])

def get_comments(review_id):
    sql = """SELECT c.content, c.sent_at, c.user_id, u.username
             FROM comments c
             JOIN users u ON u.id = c.user_id
             WHERE c.review_id = ?
             ORDER BY c.id"""
    return db.query(sql, [review_id])
