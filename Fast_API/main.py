from fastapi import FastAPI, Query, Response, status, HTTPException
from pydantic import BaseModel
from typing import Optional

app = FastAPI()

# -------------------------------
# Data Storage
# -------------------------------

products = [
    {"id": 1, "name": "Wireless Mouse", "price": 599, "category": "Electronics", "in_stock": True},
    {"id": 2, "name": "Notebook", "price": 99, "category": "Stationery", "in_stock": True},
    {"id": 3, "name": "Pen Set", "price": 49, "category": "Stationery", "in_stock": True},
    {"id": 4, "name": "USB Cable", "price": 199, "category": "Electronics", "in_stock": False}
]

# -------------------------------
# Helper
# -------------------------------

def find_product(product_id: int):
    for p in products:
        if p["id"] == product_id:
            return p
    return None

# -------------------------------
# Root
# -------------------------------

@app.get("/")
def home():
    return {"message": "FastAPI is running"}

# -------------------------------
# STATIC PRODUCT ROUTES
# ✅ FIX: All static/specific routes MUST come before /{product_id} dynamic routes
# -------------------------------

@app.get("/products")
def get_products():
    return {"products": products, "total": len(products)}


@app.get("/products/instock")
def get_instock():
    available = [p for p in products if p["in_stock"]]
    return {"in_stock_products": available, "count": len(available)}


@app.get("/products/deals")
def get_deals():
    cheapest = min(products, key=lambda p: p["price"])
    expensive = max(products, key=lambda p: p["price"])
    return {"best_deal": cheapest, "premium_pick": expensive}


@app.get("/products/filter")
def filter_products(
    category: str = Query(None),
    max_price: int = Query(None),
    min_price: int = Query(None)
):
    result = products[:]  # ✅ FIX: Copy list to avoid mutating original

    if category:
        result = [p for p in result if p["category"].lower() == category.lower()]
    if max_price is not None:  # ✅ FIX: Use 'is not None' so price=0 still works
        result = [p for p in result if p["price"] <= max_price]
    if min_price is not None:
        result = [p for p in result if p["price"] >= min_price]

    return {"products": result, "count": len(result)}


@app.get("/products/summary")
def product_summary():
    in_stock = [p for p in products if p["in_stock"]]
    out_stock = [p for p in products if not p["in_stock"]]
    expensive = max(products, key=lambda p: p["price"])
    cheapest = min(products, key=lambda p: p["price"])
    categories = list(set(p["category"] for p in products))

    return {
        "total_products": len(products),
        "in_stock_count": len(in_stock),
        "out_of_stock_count": len(out_stock),
        "most_expensive": {"name": expensive["name"], "price": expensive["price"]},
        "cheapest": {"name": cheapest["name"], "price": cheapest["price"]},
        "categories": categories
    }


@app.get("/products/audit")
def product_audit():
    in_stock_list = [p for p in products if p["in_stock"]]
    out_stock_list = [p for p in products if not p["in_stock"]]
    stock_value = sum(p["price"] * 10 for p in in_stock_list)
    priciest = max(products, key=lambda p: p["price"])

    return {
        "total_products": len(products),
        "in_stock_count": len(in_stock_list),
        "out_of_stock_names": [p["name"] for p in out_stock_list],
        "total_stock_value": stock_value,
        "most_expensive": {
            "name": priciest["name"],
            "price": priciest["price"]
        }
    }


@app.get("/products/category/{category_name}")
def get_by_category(category_name: str):
    result = [p for p in products if p["category"].lower() == category_name.lower()]

    if not result:
        raise HTTPException(status_code=404, detail="No products found in this category")  # ✅ FIX: Proper 404

    return {"category": category_name, "products": result, "total": len(result)}


@app.get("/products/search/{keyword}")
def search_products(keyword: str):
    results = [p for p in products if keyword.lower() in p["name"].lower()]

    if not results:
        raise HTTPException(status_code=404, detail="No products matched your search")  # ✅ FIX: Proper 404

    return {"keyword": keyword, "results": results, "total_matches": len(results)}


# -------------------------------
# POST - Add Product
# -------------------------------

class NewProduct(BaseModel):
    name: str
    price: int
    category: str
    in_stock: bool = True


@app.post("/products", status_code=status.HTTP_201_CREATED)
def add_product(product: NewProduct):
    for p in products:
        if p["name"].lower() == product.name.lower():
            raise HTTPException(status_code=400, detail="Product already exists")  # ✅ FIX: Proper 400

    next_id = max(p["id"] for p in products) + 1

    new_product = {
        "id": next_id,
        "name": product.name,
        "price": product.price,
        "category": product.category,
        "in_stock": product.in_stock
    }

    products.append(new_product)
    return {"message": "Product added", "product": new_product}


# -------------------------------
# PUT - Bulk Discount
# ✅ FIX: Moved ABOVE /{product_id} so it isn't swallowed by the dynamic route
# -------------------------------

@app.put("/products/discount")
def bulk_discount(
    category: str = Query(...),
    discount_percent: int = Query(..., ge=1, le=99)
):
    updated = []

    for p in products:
        if p["category"].lower() == category.lower():
            p["price"] = int(p["price"] * (1 - discount_percent / 100))
            updated.append(p)

    if not updated:
        raise HTTPException(status_code=404, detail=f"No products found in category: {category}")  # ✅ FIX: Proper 404

    return {
        "message": f"{discount_percent}% discount applied to {category}",
        "updated_count": len(updated),
        "updated_products": updated
    }


# -------------------------------
# DYNAMIC PRODUCT ROUTES
# ✅ These must come LAST — /{product_id} catches anything not matched above
# -------------------------------

@app.get("/products/{product_id}")
def get_product(product_id: int):
    product = find_product(product_id)

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")  # ✅ FIX: Proper 404

    return product


@app.get("/products/{product_id}/price")
def get_product_price(product_id: int):
    product = find_product(product_id)

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    return {"name": product["name"], "price": product["price"]}


class UpdateProduct(BaseModel):  # ✅ FIX: Use request body instead of query params for PUT
    price: Optional[int] = None
    in_stock: Optional[bool] = None


@app.put("/products/{product_id}")
def update_product(product_id: int, updates: UpdateProduct):
    product = find_product(product_id)

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    if updates.price is not None:
        product["price"] = updates.price
    if updates.in_stock is not None:
        product["in_stock"] = updates.in_stock

    return {"message": "Product updated", "product": product}


@app.delete("/products/{product_id}")
def delete_product(product_id: int):
    product = find_product(product_id)

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    products.remove(product)
    return {"message": f"Product '{product['name']}' deleted"}