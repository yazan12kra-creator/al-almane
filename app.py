import os
import sqlite3
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "store.db")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            specs TEXT NOT NULL,
            description TEXT NOT NULL,
            stock TEXT NOT NULL,
            image TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("SELECT COUNT(*) AS cnt FROM products")
    count = cursor.fetchone()["cnt"]

    if count == 0:
        initial_products = [
            (
                "مكيف هواء سبليت إنفرتر",
                "تبريد",
                550.0,
                "2 طن • موفر للطاقة • واي فاي",
                "تبريد سريع جداً مع ضاغط إنفرتر صامت وموفر للكهرباء بنسبة 40%، مناسب للأجواء الحارة.",
                "متوفر (12 قطعة)",
                "https://images.unsplash.com/photo-1621905251189-08b45d6a269e?auto=format&fit=crop&w=800&q=80",
            ),
            (
                "شاشة ذكية 65 بوصة 4K OLED",
                "شاشات",
                890.0,
                "120Hz • HDR10+ • نظام أندرويد",
                "ألوان سينمائية دقيقة وتباين لانهائي مع صوت محيطي مدمج وإطار معدني فائق النحافة.",
                "متوفر (5 قطع)",
                "https://images.unsplash.com/photo-1593359677879-a4bb92f829d1?auto=format&fit=crop&w=800&q=80",
            ),
            (
                "ثلاجة ذكية ستانلس ستيل",
                "مطبخ",
                1150.0,
                "24 قدم • بابين • شاشة لمس",
                "نظام تبريد مزدوج يمنع اختلاط الروائح مع تحكم رقمي كامل بدرجة الحرارة.",
                "متوفر (4 قطع)",
                "https://images.unsplash.com/photo-1584568694244-14fbdf83bd30?auto=format&fit=crop&w=800&q=80",
            ),
            (
                "غسالة ومجفف ملابس أمامي",
                "مطبخ",
                620.0,
                "10 كغم • بخار صحي • 1400 دورة",
                "تقنية الغسيل بالبخار لإزالة البقع الصعبة وتعقيم الملابس بهدوء تام.",
                "متوفر (8 قطع)",
                "https://images.unsplash.com/photo-1626806787461-102c1bfaaea1?auto=format&fit=crop&w=800&q=80",
            ),
            (
                "مكيف عمودي ذكي للصالات",
                "تبريد",
                980.0,
                "3 طن • توزيع هواء 4 اتجاهات",
                "تصميم عصري أنيق للصالات الكبيرة والمساحات التجارية مع تحكم كامل بالريموت والتطبيق.",
                "متوفر (3 قطع)",
                "https://images.unsplash.com/photo-1585338107529-13afc5f02586?auto=format&fit=crop&w=800&q=80",
            ),
            (
                "شاشة ألعاب منحنية 34 بوصة",
                "شاشات",
                470.0,
                "165Hz • 1ms • QHD",
                "استجابة فائقة السرعة وانحناء مريح للعين لتجربة لعب وعمل احترافية.",
                "متوفر (9 قطع)",
                "https://images.unsplash.com/photo-1527443224154-c4a3942d3acf?auto=format&fit=crop&w=800&q=80",
            ),
        ]

        cursor.executemany(
            """
            INSERT INTO products (name, category, price, specs, description, stock, image)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            initial_products,
        )

    conn.commit()
    conn.close()


init_db()


@app.route("/")
def home():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    conn.close()

    products = [dict(row) for row in rows]
    return render_template("index.html", products=products)


@app.route("/api/products", methods=["GET"])
def get_products():
    category = request.args.get("category", "").strip()
    search = request.args.get("search", "").strip()

    query = "SELECT * FROM products WHERE 1=1"
    params = []

    if category and category != "الكل":
        query += " AND category = ?"
        params.append(category)

    if search:
        query += " AND (name LIKE ? OR specs LIKE ? OR description LIKE ?)"
        like_val = f"%{search}%"
        params.extend([like_val, like_val, like_val])

    query += " ORDER BY id DESC"

    conn = get_db_connection()
    rows = conn.execute(query, params).fetchall()
    conn.close()

    return jsonify([dict(row) for row in rows]), 200


@app.route("/api/products", methods=["POST"])
def create_product():
    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    category = str(data.get("category", "مطبخ")).strip()
    specs = str(data.get("specs", "")).strip()
    description = str(data.get("description", "تمت إضافة المنتج من لوحة البائع.")).strip()
    stock = str(data.get("stock", "متوفر الآن")).strip()
    image = str(data.get("image", "")).strip()

    if not name:
        return jsonify({"error": "اسم المنتج مطلوب"}), 400

    try:
        price = float(data.get("price", 0))
        if price < 0:
            return jsonify({"error": "السعر لا يمكن أن يكون سالباً"}), 400
    except (TypeError, ValueError):
        return jsonify({"error": "صيغة السعر غير صحيحة"}), 400

    if not image:
        image = "https://images.unsplash.com/photo-1556911220-bff31c812dba?auto=format&fit=crop&w=800&q=80"

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO products (name, category, price, specs, description, stock, image)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (name, category, price, specs, description, stock, image),
    )
    new_id = cursor.lastrowid
    conn.commit()

    row = conn.execute("SELECT * FROM products WHERE id = ?", (new_id,)).fetchone()
    conn.close()

    return jsonify(dict(row)), 201


@app.route("/api/products/<int:product_id>", methods=["PUT", "PATCH"])
def update_product(product_id):
    data = request.get_json(silent=True) or {}

    conn = get_db_connection()
    existing = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if existing is None:
        conn.close()
        return jsonify({"error": "المنتج غير موجود"}), 404

    name = str(data.get("name", existing["name"])).strip()
    category = str(data.get("category", existing["category"])).strip()
    specs = str(data.get("specs", existing["specs"])).strip()
    description = str(data.get("description", existing["description"])).strip()
    stock = str(data.get("stock", existing["stock"])).strip()
    image = str(data.get("image", existing["image"])).strip()

    try:
        price = float(data.get("price", existing["price"]))
        if price < 0:
            conn.close()
            return jsonify({"error": "السعر لا يمكن أن يكون سالباً"}), 400
    except (TypeError, ValueError):
        conn.close()
        return jsonify({"error": "صيغة السعر غير صحيحة"}), 400

    conn.execute(
        """
        UPDATE products
        SET name = ?, category = ?, price = ?, specs = ?, description = ?, stock = ?, image = ?
        WHERE id = ?
        """,
        (name, category, price, specs, description, stock, image, product_id),
    )
    conn.commit()

    updated = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    conn.close()

    return jsonify(dict(updated)), 200


@app.route("/api/products/<int:product_id>", methods=["DELETE"])
def delete_product(product_id):
    conn = get_db_connection()
    existing = conn.execute("SELECT id FROM products WHERE id = ?", (product_id,)).fetchone()
    if existing is None:
        conn.close()
        return jsonify({"error": "المنتج غير موجود"}), 404

    conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()

    return jsonify({"deleted": True, "id": product_id}), 200


if __name__ == "__main__":
    app.run(debug=True)
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VOLT STUDIO | متجر الكهربائيات الحديثة</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@300;400;600;700;900&family=Oswald:wght@500;700&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
</head>
<body>

    <nav class="navbar">
        <a href="#" class="logo">VOLT.</a>

        <div class="nav-links">
            <a href="#products">المنتجات</a>
            <a href="#seller-view">رؤية البائع</a>
            <a href="#process">آلية العمل</a>
            <button type="button" class="btn-pill" id="openAddModalBtn">إضافة منتج +</button>
        </div>
    </nav>

    <header class="hero">
        <div class="hero-kicker reveal">تجربة تسوق كهربائيات فاخرة</div>
        <h1 class="hero-title reveal">التقنية الحديثة بأداء فائق</h1>

        <div class="hero-grid reveal">
            <div class="hero-copy">
                <p>
                    اكتشف أحدث الأجهزة الكهربائية المنزلية والتجارية بضمان حقيقي، تصميم داكن أنيق،
                    وإدارة مباشرة للأسعار والمخزون من لوحة البائع.
                </p>
                <div class="hero-actions">
                    <a href="#products" class="btn-pill">تصفح المنتجات ↗</a>
                    <button type="button" class="btn-outline" id="heroSellerBtn">إدارة الأسعار (للبائع)</button>
                </div>
            </div>

            <div class="hero-badge-card">
                <span class="badge-dot"></span>
                <div>
                    <div class="badge-title">جاهز للنشر السحابي</div>
                    <div class="badge-sub">Flask • SQLite • GitHub • PythonAnywhere</div>
                </div>
            </div>
        </div>
    </header>

    <section class="stats-section reveal" aria-label="إحصائيات المتجر">
        <div class="stats-grid">
            <div class="stat-item">
                <div class="stat-value" id="statTotalProducts">{{ products|length }}</div>
                <div class="stat-label">منتج نشط في الكتالوج</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">100%</div>
                <div class="stat-label">ضمان أصلي معتمد</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">24h</div>
                <div class="stat-label">توصيل سريع داخل المدينة</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">SQLite</div>
                <div class="stat-label">حفظ دائم للأسعار والمخزون</div>
            </div>
        </div>
    </section>

    <section id="products" class="catalog-section">
        <div class="section-header reveal">
            <div>
                <div class="section-kicker">الكتالوج المباشر</div>
                <h2 class="section-title">أبرز المنتجات الكهربائية</h2>
            </div>

            <div class="controls-bar">
                <input
                    type="search"
                    id="searchInput"
                    class="search-input"
                    placeholder="ابحث عن مكيف، شاشة، ثلاجة..."
                    aria-label="بحث عن منتج"
                >

                <div class="filters" role="group" aria-label="تصنيف المنتجات">
                    <button type="button" class="btn-outline filter-btn active" data-category="الكل">الكل</button>
                    <button type="button" class="btn-outline filter-btn" data-category="تبريد">تبريد</button>
                    <button type="button" class="btn-outline filter-btn" data-category="شاشات">شاشات</button>
                    <button type="button" class="btn-outline filter-btn" data-category="مطبخ">مطبخ</button>
                </div>
            </div>
        </div>

        <div class="products-grid" id="productsGrid">
            {% for p in products %}
            <article
                class="product-card reveal"
                data-id="{{ p.id }}"
                data-category="{{ p.category }}"
                data-name="{{ p.name }}"
                data-price="{{ p.price }}"
                data-specs="{{ p.specs }}"
                data-description="{{ p.description }}"
                data-stock="{{ p.stock }}"
                data-image="{{ p.image }}"
            >
                <div class="card-media">
                    <span class="category-chip">{{ p.category }}</span>
                    <img src="{{ p.image }}" alt="{{ p.name }}" loading="lazy">
                </div>

                <div class="card-content">
                    <h3 class="card-title">{{ p.name }}</h3>
                    <p class="card-specs">{{ p.specs }}</p>
                    <p class="card-stock">{{ p.stock }}</p>

                    <div class="card-bottom">
                        <div class="price-box">
                            <span class="price-currency">$</span>
                            <span class="price-amount">{{ "%.0f"|format(p.price) }}</span>
                        </div>

                        <div class="card-actions">
                            <button type="button" class="icon-btn edit-product-btn" title="تعديل المنتج والسعر">✎</button>
                            <button type="button" class="arrow-btn view-product-btn" title="عرض التفاصيل">↗</button>
                        </div>
                    </div>
                </div>
            </article>
            {% endfor %}
        </div>

        <div class="empty-state" id="emptyState" style="display: none;">
            لا توجد منتجات مطابقة للبحث أو القسم المحدد حالياً.
        </div>
    </section>

    <section id="seller-view" class="seller-section">
        <div class="section-header reveal">
            <div>
                <div class="section-kicker">لوحة الإدارة</div>
                <h2 class="section-title">كيف يرى البائع المنتجات وأسعارها</h2>
            </div>
            <button type="button" class="btn-pill" id="tableAddBtn">إضافة منتج جديد +</button>
        </div>

        <div class="table-wrapper reveal">
            <table class="seller-table">
                <thead>
                    <tr>
                        <th>#</th>
                        <th>المنتج</th>
                        <th>القسم</th>
                        <th>المخزون</th>
                        <th>السعر الحالي</th>
                        <th>إجراءات البائع</th>
                    </tr>
                </thead>
                <tbody id="sellerTableBody">
                    {% for p in products %}
                    <tr data-row-id="{{ p.id }}">
                        <td>{{ p.id }}</td>
                        <td class="table-name">{{ p.name }}</td>
                        <td>{{ p.category }}</td>
                        <td>{{ p.stock }}</td>
                        <td class="table-price">${{ "%.0f"|format(p.price) }}</td>
                        <td class="table-actions">
                            <button type="button" class="mini-btn edit-row-btn" data-id="{{ p.id }}">تعديل</button>
                            <button type="button" class="mini-btn danger delete-row-btn" data-id="{{ p.id }}">حذف</button>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </section>

    <section id="process" class="process-section">
        <div class="process-grid reveal">
            <div class="process-card">
                <div class="process-num">01</div>
                <h3>إضافة المنتج</h3>
                <p>يدخل البائع الاسم، القسم، المواصفات، ورابط الصورة ليُحفظ مباشرة في قاعدة البيانات.</p>
            </div>
            <div class="process-card">
                <div class="process-num">02</div>
                <h3>تحديث الأسعار</h3>
                <p>تعديل السعر أو حالة المخزون ينعكس فوراً في الواجهة وجدول البائع دون فقدان البيانات.</p>
            </div>
            <div class="process-card">
                <div class="process-num">03</div>
                <h3>بحث وفلترة سلسة</h3>
                <p>يتنقل الزبون بين الأقسام والنتائج بحركات ناعمة وواضحة على الجوال والحاسوب.</p>
            </div>
            <div class="process-card">
                <div class="process-num">04</div>
                <h3>نشر مستقر</h3>
                <p>متوافق مع GitHub وPythonAnywhere مع حفظ ملف store.db في مجلد المشروع.</p>
            </div>
        </div>
    </section>

    <footer class="footer-cta reveal">
        <div>
            <h2>جاهز لإطلاق متجرك الكهربائي؟</h2>
            <p>أضف منتجاتك الأولى أو عدّل أسعارها من لوحة البائع الآن.</p>
        </div>
        <button type="button" class="btn-pill" id="footerSellerBtn">فتح لوحة البائع ↗</button>
    </footer>

    <!-- Modal: Product Details -->
    <div class="modal-backdrop" id="detailModal" aria-hidden="true">
        <div class="modal-card">
            <button type="button" class="modal-close" data-close="detailModal">✕</button>
            <img id="detailImg" src="" alt="" class="modal-image">
            <div class="modal-meta">
                <span id="detailCategory" class="category-chip static"></span>
                <span id="detailStock" class="modal-stock"></span>
            </div>
            <h3 id="detailName" class="modal-title"></h3>
            <p id="detailSpecs" class="modal-specs"></p>
            <p id="detailDesc" class="modal-desc"></p>
            <div class="modal-footer">
                <div class="price-box">
                    <span class="price-currency">$</span>
                    <span id="detailPrice" class="price-amount"></span>
                </div>
                <button type="button" class="btn-pill" id="detailEditBtn">تعديل السعر ✎</button>
            </div>
        </div>
    </div>

    <!-- Modal: Add / Edit Product (Seller) -->
    <div class="modal-backdrop" id="sellerModal" aria-hidden="true">
        <div class="modal-card">
            <button type="button" class="modal-close" data-close="sellerModal">✕</button>
            <h3 id="sellerModalTitle" class="modal-title">إضافة منتج كهربائي</h3>

            <form id="sellerForm">
                <input type="hidden" id="productIdInput">

                <div class="form-group">
                    <label for="nameInput">اسم المنتج</label>
                    <input type="text" id="nameInput" required placeholder="مثال: مكيف سبليت 2 طن">
                </div>

                <div class="form-row">
                    <div class="form-group">
                        <label for="categoryInput">القسم</label>
                        <select id="categoryInput">
                            <option value="تبريد">تبريد</option>
                            <option value="شاشات">شاشات</option>
                            <option value="مطبخ">مطبخ</option>
                        </select>
                    </div>

                    <div class="form-group">
                        <label for="priceInput">السعر ($)</label>
                        <input type="number" id="priceInput" step="0.01" min="0" required placeholder="550">
                    </div>
                </div>

                <div class="form-group">
                    <label for="specsInput">المواصفات المختصرة</label>
                    <input type="text" id="specsInput" required placeholder="مثال: إنفرتر • موفر للطاقة • ضمان سنة">
                </div>

                <div class="form-group">
                    <label for="stockInput">حالة المخزون</label>
                    <input type="text" id="stockInput" value="متوفر الآن" placeholder="مثال: متوفر (7 قطع)">
                </div>

                <div class="form-group">
                    <label for="imageInput">رابط صورة المنتج (اختياري)</label>
                    <input type="url" id="imageInput" placeholder="https://...">
                </div>

                <div class="form-group">
                    <label for="descInput">الوصف التفصيلي</label>
                    <textarea id="descInput" rows="3" placeholder="اكتب وصفاً مختصراً للجهاز..."></textarea>
                </div>

                <div class="form-submit-row">
                    <button type="submit" class="btn-pill full-width" id="sellerSubmitBtn">حفظ المنتج ↗</button>
                </div>
            </form>
        </div>
    </div>

    <div class="toast" id="toast" role="status" aria-live="polite"></div>

    <script src="{{ url_for('static', filename='app.js') }}"></script>
</body>
</html>
:root {
    --bg-main: #0e0e10;
    --bg-elevated: #141417;
    --bg-card: #161618;
    --bg-card-hover: #1d1d21;
    --border-subtle: #2a2a2e;
    --border-strong: rgba(255, 255, 255, 0.28);
    --text-primary: #e8e8e6;
    --text-secondary: #8a8a93;
    --accent-white: #ffffff;
    --accent-dark: #0e0e10;
    --danger-bg: rgba(220, 53, 69, 0.14);
    --danger-text: #ff7b88;
    --danger-border: rgba(255, 123, 136, 0.35);
    --radius-lg: 20px;
    --radius-md: 14px;
    --radius-sm: 10px;
    --ease-smooth: cubic-bezier(0.16, 1, 0.3, 1);
}

*,
*::before,
*::after {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
}

html {
    scroll-behavior: smooth;
}

body {
    background-color: var(--bg-main);
    color: var(--text-primary);
    font-family: 'Cairo', sans-serif;
    line-height: 1.65;
    overflow-x: hidden;
    -webkit-font-smoothing: antialiased;
}

/* Navbar */
.navbar {
    position: fixed;
    top: 0;
    inset-inline: 0;
    z-index: 900;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 16px 5%;
    background: rgba(14, 14, 16, 0.8);
    backdrop-filter: blur(16px);
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}

.logo {
    font-family: 'Oswald', sans-serif;
    font-size: 1.65rem;
    font-weight: 700;
    letter-spacing: 2px;
    color: var(--accent-white);
    text-decoration: none;
}

.nav-links {
    display: flex;
    align-items: center;
    gap: 26px;
}

.nav-links a {
    color: var(--text-secondary);
    text-decoration: none;
    font-size: 0.92rem;
    font-weight: 600;
    transition: color 0.25s ease;
}

.nav-links a:hover {
    color: var(--accent-white);
}

/* Buttons */
.btn-pill {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    padding: 10px 22px;
    border-radius: 999px;
    border: 1px solid var(--accent-white);
    background: var(--accent-white);
    color: var(--accent-dark);
    font-family: 'Cairo', sans-serif;
    font-size: 0.9rem;
    font-weight: 700;
    text-decoration: none;
    cursor: pointer;
    transition: transform 0.25s var(--ease-smooth), box-shadow 0.25s ease;
}

.btn-pill:hover {
    transform: translateY(-2px);
    box-shadow: 0 10px 24px rgba(255, 255, 255, 0.16);
}

.btn-outline {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: 9px 18px;
    border-radius: 999px;
    border: 1px solid var(--border-subtle);
    background: transparent;
    color: var(--text-primary);
    font-family: 'Cairo', sans-serif;
    font-size: 0.88rem;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.25s var(--ease-smooth);
}

.btn-outline:hover,
.btn-outline.active {
    background: var(--accent-white);
    color: var(--accent-dark);
    border-color: var(--accent-white);
}

.full-width {
    width: 100%;
}

/* Hero Section */
.hero {
    min-height: 88vh;
    padding: 132px 5% 64px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    background:
        radial-gradient(circle at 78% 26%, rgba(255, 255, 255, 0.09) 0%, transparent 52%),
        radial-gradient(circle at 15% 80%, rgba(255, 255, 255, 0.04) 0%, transparent 45%);
}

.hero-kicker {
    color: var(--text-secondary);
    font-size: 0.95rem;
    letter-spacing: 1.5px;
    margin-bottom: 14px;
}

.hero-title {
    font-size: clamp(2.8rem, 7.8vw, 6.2rem);
    font-weight: 900;
    line-height: 1.05;
    max-width: 920px;
    margin-bottom: 34px;
    background: linear-gradient(180deg, #ffffff 0%, #9b9ba4 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.hero-grid {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    flex-wrap: wrap;
    gap: 28px;
}

.hero-copy p {
    max-width: 520px;
    color: var(--text-secondary);
    font-size: 1.02rem;
}

.hero-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 14px;
    margin-top: 24px;
}

.hero-badge-card {
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 16px 22px;
    border-radius: var(--radius-md);
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
}

.badge-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: var(--accent-white);
    box-shadow: 0 0 12px rgba(255, 255, 255, 0.8);
}

.badge-title {
    font-size: 0.92rem;
    font-weight: 700;
}

.badge-sub {
    font-size: 0.78rem;
    color: var(--text-secondary);
}

/* Stats */
.stats-section {
    padding: 0 5% 72px;
}

.stats-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-lg);
    overflow: hidden;
}

.stat-item {
    padding: 32px 24px;
    text-align: center;
    border-inline-end: 1px solid var(--border-subtle);
    transition: background 0.3s ease;
}

.stat-item:last-child {
    border-inline-end: none;
}

.stat-item:hover {
    background: var(--bg-card-hover);
}

.stat-value {
    font-family: 'Oswald', sans-serif;
    font-size: 2.5rem;
    color: var(--accent-white);
    line-height: 1.05;
    margin-bottom: 8px;
}

.stat-label {
    color: var(--text-secondary);
    font-size: 0.88rem;
    font-weight: 600;
}

/* Sections & Headers */
.catalog-section,
.seller-section,
.process-section {
    padding: 36px 5% 76px;
}

.section-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    flex-wrap: wrap;
    gap: 20px;
    margin-bottom: 32px;
}

.section-kicker {
    color: var(--text-secondary);
    font-size: 0.84rem;
    margin-bottom: 4px;
}

.section-title {
    font-size: clamp(1.5rem, 3vw, 2.2rem);
    font-weight: 800;
}

.controls-bar {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    align-items: center;
}

.search-input {
    min-width: 240px;
    padding: 10px 16px;
    border-radius: 999px;
    border: 1px solid var(--border-subtle);
    background: var(--bg-card);
    color: var(--text-primary);
    font-family: 'Cairo', sans-serif;
    font-size: 0.9rem;
    outline: none;
    transition: border-color 0.25s ease;
}

.search-input:focus {
    border-color: var(--border-strong);
}

.filters {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}

/* Product Cards */
.products-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(310px, 1fr));
    gap: 24px;
}

.product-card {
    display: flex;
    flex-direction: column;
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-lg);
    overflow: hidden;
    transition: transform 0.4s var(--ease-smooth), border-color 0.3s ease;
}

.product-card:hover {
    transform: translateY(-6px);
    border-color: var(--border-strong);
}

.card-media {
    position: relative;
    height: 224px;
    background: #101012;
    overflow: hidden;
}

.card-media img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    filter: grayscale(18%);
    transition: transform 0.65s var(--ease-smooth), filter 0.4s ease;
}

.product-card:hover .card-media img {
    transform: scale(1.06);
    filter: grayscale(0%);
}

.category-chip {
    position: absolute;
    top: 14px;
    inset-inline-start: 14px;
    padding: 4px 12px;
    border-radius: 999px;
    background: rgba(14, 14, 16, 0.78);
    backdrop-filter: blur(8px);
    border: 1px solid var(--border-subtle);
    font-size: 0.78rem;
    font-weight: 600;
}

.category-chip.static {
    position: static;
}

.card-content {
    display: flex;
    flex-direction: column;
    flex: 1;
    padding: 22px;
}

.card-title {
    font-size: 1.2rem;
    font-weight: 700;
    margin-bottom: 6px;
}

.card-specs {
    color: var(--text-secondary);
    font-size: 0.86rem;
    margin-bottom: 8px;
}

.card-stock {
    color: var(--text-primary);
    font-size: 0.82rem;
    opacity: 0.85;
    margin-bottom: 18px;
}

.card-bottom {
    margin-top: auto;
    padding-top: 14px;
    border-top: 1px solid rgba(255, 255, 255, 0.06);
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.price-box {
    display: inline-flex;
    align-items: baseline;
    gap: 3px;
    font-family: 'Oswald', sans-serif;
    color: var(--accent-white);
}

.price-currency {
    font-size: 1.15rem;
    color: var(--text-secondary);
}

.price-amount {
    font-size: 1.75rem;
    font-weight: 700;
}

.card-actions {
    display: flex;
    align-items: center;
    gap: 8px;
}

.icon-btn,
.arrow-btn {
    width: 40px;
    height: 40px;
    border-radius: 50%;
    border: 1px solid var(--border-subtle);
    background: transparent;
    color: var(--accent-white);
    font-size: 1rem;
    cursor: pointer;
    transition: all 0.3s var(--ease-smooth);
}

.icon-btn:hover {
    background: var(--bg-card-hover);
    border-color: var(--border-strong);
}

.arrow-btn:hover,
.product-card:hover .arrow-btn {
    background: var(--accent-white);
    color: var(--accent-dark);
    border-color: var(--accent-white);
    transform: rotate(-45deg);
}

.empty-state {
    margin-top: 24px;
    padding: 36px;
    text-align: center;
    border-radius: var(--radius-md);
    border: 1px dashed var(--border-subtle);
    color: var(--text-secondary);
}

/* Seller Table */
.table-wrapper {
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-lg);
    overflow-x: auto;
}

.seller-table {
    width: 100%;
    border-collapse: collapse;
    min-width: 680px;
}

.seller-table th,
.seller-table td {
    padding: 16px 18px;
    text-align: right;
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
    font-size: 0.9rem;
}

.seller-table th {
    color: var(--text-secondary);
    font-weight: 700;
    background: var(--bg-elevated);
}

.table-price {
    font-family: 'Oswald', sans-serif;
    font-size: 1.15rem;
    color: var(--accent-white);
}

.table-actions {
    display: flex;
    gap: 8px;
}

.mini-btn {
    padding: 6px 14px;
    border-radius: 999px;
    border: 1px solid var(--border-subtle);
    background: transparent;
    color: var(--text-primary);
    font-family: 'Cairo', sans-serif;
    font-size: 0.8rem;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.2s ease;
}

.mini-btn:hover {
    background: var(--accent-white);
    color: var(--accent-dark);
}

.mini-btn.danger {
    border-color: var(--danger-border);
    background: var(--danger-bg);
    color: var(--danger-text);
}

.mini-btn.danger:hover {
    background: #dc3545;
    color: #ffffff;
}

/* Process Section */
.process-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-lg);
    overflow: hidden;
}

.process-card {
    padding: 28px 24px;
    border-inline-end: 1px solid var(--border-subtle);
}

.process-card:last-child {
    border-inline-end: none;
}

.process-num {
    font-family: 'Oswald', sans-serif;
    color: var(--text-secondary);
    font-size: 1rem;
    margin-bottom: 10px;
}

.process-card h3 {
    font-size: 1.1rem;
    margin-bottom: 8px;
}

.process-card p {
    color: var(--text-secondary);
    font-size: 0.88rem;
}

/* Footer CTA */
.footer-cta {
    margin: 16px 5% 64px;
    padding: 48px 6%;
    border-radius: var(--radius-lg);
    border: 1px solid var(--border-subtle);
    background: linear-gradient(125deg, #161618 0%, #34343a 50%, #161618 100%);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 24px;
}

.footer-cta h2 {
    font-size: clamp(1.6rem, 3.5vw, 2.5rem);
    font-weight: 900;
}

.footer-cta p {
    color: var(--text-secondary);
    margin-top: 6px;
}

/* Modals */
.modal-backdrop {
    position: fixed;
    inset: 0;
    z-index: 2000;
    display: none;
    justify-content: center;
    align-items: center;
    padding: 20px;
    background: rgba(0, 0, 0, 0.82);
    backdrop-filter: blur(10px);
}

.modal-backdrop.open {
    display: flex;
}

.modal-card {
    position: relative;
    width: 100%;
    max-width: 560px;
    max-height: 90vh;
    overflow-y: auto;
    padding: 28px;
    border-radius: var(--radius-lg);
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    animation: modalAppear 0.3s var(--ease-smooth);
}

@keyframes modalAppear {
    from {
        opacity: 0;
        transform: translateY(18px) scale(0.97);
    }
    to {
        opacity: 1;
        transform: translateY(0) scale(1);
    }
}

.modal-close {
    position: absolute;
    top: 18px;
    inset-inline-start: 18px;
    width: 36px;
    height: 36px;
    border-radius: 50%;
    border: 1px solid var(--border-subtle);
    background: var(--bg-elevated);
    color: var(--text-primary);
    cursor: pointer;
}

.modal-image {
    width: 100%;
    height: 220px;
    object-fit: cover;
    border-radius: var(--radius-md);
    margin-bottom: 16px;
}

.modal-meta {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 10px;
}

.modal-stock {
    color: var(--text-secondary);
    font-size: 0.84rem;
}

.modal-title {
    font-size: 1.4rem;
    font-weight: 800;
    margin-bottom: 6px;
}

.modal-specs {
    color: var(--text-secondary);
    font-size: 0.9rem;
    margin-bottom: 12px;
}

.modal-desc {
    font-size: 0.96rem;
    margin-bottom: 18px;
}

.modal-footer {
    padding-top: 16px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    display: flex;
    justify-content: space-between;
    align-items: center;
}

/* Forms */
.form-group {
    margin-bottom: 14px;
}

.form-group label {
    display: block;
    font-size: 0.86rem;
    color: var(--text-secondary);
    margin-bottom: 6px;
}

.form-group input,
.form-group select,
.form-group textarea {
    width: 100%;
    padding: 10px 14px;
    border-radius: var(--radius-sm);
    border: 1px solid var(--border-subtle);
    background: var(--bg-main);
    color: var(--text-primary);
    font-family: 'Cairo', sans-serif;
    font-size: 0.92rem;
}

.form-row {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
}

.form-submit-row {
    margin-top: 10px;
}

/* Toast */
.toast {
    position: fixed;
    bottom: 24px;
    inset-inline-start: 24px;
    z-index: 3000;
    padding: 12px 20px;
    border-radius: 999px;
    background: var(--accent-white);
    color: var(--accent-dark);
    font-weight: 700;
    font-size: 0.88rem;
    opacity: 0;
    transform: translateY(16px);
    pointer-events: none;
    transition: all 0.3s var(--ease-smooth);
}

.toast.show {
    opacity: 1;
    transform: translateY(0);
}

/* Scroll Reveal */
.reveal {
    opacity: 0;
    transform: translateY(26px);
    transition: opacity 0.75s ease, transform 0.75s var(--ease-smooth);
}

.reveal.visible {
    opacity: 1;
    transform: translateY(0);
}

@media (max-width: 768px) {
    .nav-links a {
        display: none;
    }

    .form-row {
        grid-template-columns: 1fr;
    }

    .stat-item,
    .process-card {
        border-inline-end: none;
        border-bottom: 1px solid var(--border-subtle);
    }
}
document.addEventListener("DOMContentLoaded", () => {
    const productsGrid = document.getElementById("productsGrid");
    const sellerTableBody = document.getElementById("sellerTableBody");
    const emptyState = document.getElementById("emptyState");
    const statTotalProducts = document.getElementById("statTotalProducts");
    const searchInput = document.getElementById("searchInput");
    const filterButtons = document.querySelectorAll(".filter-btn");

    const detailModal = document.getElementById("detailModal");
    const sellerModal = document.getElementById("sellerModal");
    const sellerForm = document.getElementById("sellerForm");
    const sellerModalTitle = document.getElementById("sellerModalTitle");
    const sellerSubmitBtn = document.getElementById("sellerSubmitBtn");

    const productIdInput = document.getElementById("productIdInput");
    const nameInput = document.getElementById("nameInput");
    const categoryInput = document.getElementById("categoryInput");
    const priceInput = document.getElementById("priceInput");
    const specsInput = document.getElementById("specsInput");
    const stockInput = document.getElementById("stockInput");
    const imageInput = document.getElementById("imageInput");
    const descInput = document.getElementById("descInput");

    const detailImg = document.getElementById("detailImg");
    const detailCategory = document.getElementById("detailCategory");
    const detailStock = document.getElementById("detailStock");
    const detailName = document.getElementById("detailName");
    const detailSpecs = document.getElementById("detailSpecs");
    const detailDesc = document.getElementById("detailDesc");
    const detailPrice = document.getElementById("detailPrice");
    const detailEditBtn = document.getElementById("detailEditBtn");

    const toastEl = document.getElementById("toast");

    let activeCategory = "الكل";
    let currentDetailProductId = null;

    function showToast(message) {
        if (!toastEl) return;
        toastEl.textContent = message;
        toastEl.classList.add("show");
        clearTimeout(showToast._timer);
        showToast._timer = setTimeout(() => {
            toastEl.classList.remove("show");
        }, 2800);
    }

    function openModal(modal) {
        if (!modal) return;
        modal.classList.add("open");
        modal.setAttribute("aria-hidden", "false");
    }

    function closeModal(modal) {
        if (!modal) return;
        modal.classList.remove("open");
        modal.setAttribute("aria-hidden", "true");
    }

    document.querySelectorAll("[data-close]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const targetId = btn.getAttribute("data-close");
            closeModal(document.getElementById(targetId));
        });
    });

    [detailModal, sellerModal].forEach((modal) => {
        if (!modal) return;
        modal.addEventListener("click", (event) => {
            if (event.target === modal) {
                closeModal(modal);
            }
        });
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            closeModal(detailModal);
            closeModal(sellerModal);
        }
    });

    // Scroll Reveal Observer
    const revealObserver = new IntersectionObserver(
        (entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.classList.add("visible");
                }
            });
        },
        { threshold: 0.1 }
    );

    function observeReveals() {
        document.querySelectorAll(".reveal").forEach((el) => {
            revealObserver.observe(el);
        });
    }

    observeReveals();

    // Filtering & Searching
    function applyFilters() {
        const query = (searchInput ? searchInput.value : "").trim().toLowerCase();
        const cards = productsGrid ? productsGrid.querySelectorAll(".product-card") : [];
        let visibleCount = 0;

        cards.forEach((card) => {
            const category = card.dataset.category || "";
            const name = (card.dataset.name || "").toLowerCase();
            const specs = (card.dataset.specs || "").toLowerCase();
            const desc = (card.dataset.description || "").toLowerCase();

            const matchCategory = activeCategory === "الكل" || category === activeCategory;
            const matchSearch =
                !query ||
                name.includes(query) ||
                specs.includes(query) ||
                desc.includes(query);

            if (matchCategory && matchSearch) {
                card.style.display = "flex";
                card.classList.add("visible");
                visibleCount += 1;
            } else {
                card.style.display = "none";
            }
        });

        if (emptyState) {
            emptyState.style.display = visibleCount === 0 ? "block" : "none";
        }
    }

    filterButtons.forEach((btn) => {
        btn.addEventListener("click", () => {
            filterButtons.forEach((b) => b.classList.remove("active"));
            btn.classList.add("active");
            activeCategory = btn.dataset.category || "الكل";
