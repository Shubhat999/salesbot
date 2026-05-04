"""
tools/product.py
Tool: get_product_info
Keyword search across the SQLite products table.
Zero hallucination — only returns real DB rows.
"""

from db.database import get_connection


def get_product_info(query: str) -> dict:
    """
    Search products using LIKE matching on name, description, features.

    Returns structured product list or a 'not found' response.
    """
    if not query or not query.strip():
        return {"found": False, "message": "Search query was empty."}

    keywords = query.strip().lower().split()
    conn = get_connection()
    cur = conn.cursor()

    conditions, params = [], []
    for kw in keywords:
        like = f"%{kw}%"
        conditions.append(
            "(LOWER(name) LIKE ? OR LOWER(description) LIKE ? OR LOWER(features) LIKE ?)"
        )
        params.extend([like, like, like])

    sql = f"""
        SELECT id, name, price, description, features
        FROM products
        WHERE {" OR ".join(conditions)}
        LIMIT 5
    """
    rows = cur.execute(sql, params).fetchall()
    conn.close()

    if not rows:
        return {
            "found": False,
            "message": f"No products found matching '{query}'. Please check our catalog for available products.",
        }

    return {
        "found": True,
        "products": [
            {
                "id":          row["id"],
                "name":        row["name"],
                "price":       f"${row['price']:.2f}/month",
                "description": row["description"],
                "features":    row["features"].split(", "),
            }
            for row in rows
        ],
    }
