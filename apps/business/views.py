"""
Mock e-commerce business views.
No database tables are used — data is in-memory.
The real purpose of these views is to demonstrate the access control system:
  - 401 when unauthenticated
  - 403 when authenticated but lacking the required permission
  - 200 with data scoped to the user's ownership vs. all-access rules
"""
from rest_framework.decorators import api_view
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema

from core.permissions import require_permission, check_permission

# ─── Mock data ────────────────────────────────────────────────────────────────
# owner_id values correspond to seed users: admin=1, manager=2, user=3, guest=4

MOCK_PRODUCTS = [
    {"id": 1, "name": "Laptop Pro X",        "price": 1299.99, "store_id": 1, "owner_id": 3},
    {"id": 2, "name": "Wireless Mouse",       "price": 29.99,   "store_id": 1, "owner_id": 3},
    {"id": 3, "name": "Mechanical Keyboard",  "price": 89.99,   "store_id": 2, "owner_id": 2},
    {"id": 4, "name": "4K Monitor",           "price": 449.99,  "store_id": 2, "owner_id": 2},
]

MOCK_STORES = [
    {"id": 1, "name": "Tech Hub",     "city": "Tashkent",   "owner_id": 2},
    {"id": 2, "name": "Gadget World", "city": "Samarkand",  "owner_id": 2},
    {"id": 3, "name": "My Shop",      "city": "Bukhara",    "owner_id": 3},
]

MOCK_ORDERS = [
    {"id": 1, "product_id": 1, "quantity": 2, "total": 2599.98, "status": "delivered", "owner_id": 3},
    {"id": 2, "product_id": 3, "quantity": 1, "total": 89.99,   "status": "pending",   "owner_id": 4},
    {"id": 3, "product_id": 2, "quantity": 3, "total": 89.97,   "status": "shipped",   "owner_id": 3},
    {"id": 4, "product_id": 4, "quantity": 1, "total": 449.99,  "status": "pending",   "owner_id": 4},
]


# ─── Products ─────────────────────────────────────────────────────────────────

@extend_schema(tags=["Business"], summary="List products", description="Returns all products for admin/manager. Regular users see only their own products. Requires `read` permission on `products`.")
@api_view(["GET"])
@require_permission("products", "read")
def products_list(request):
    if check_permission(request.user, "products", "read_all"):
        return Response({"products": MOCK_PRODUCTS})
    owned = [p for p in MOCK_PRODUCTS if p["owner_id"] == request.user.id]
    return Response({"products": owned})


@extend_schema(tags=["Business"], summary="Get a single product")
@api_view(["GET"])
@require_permission("products", "read")
def product_detail(request, pk):
    product = next((p for p in MOCK_PRODUCTS if p["id"] == pk), None)
    if product is None:
        return Response({"error": "Product not found."}, status=404)
    if not check_permission(request.user, "products", "read_all"):
        if product["owner_id"] != request.user.id:
            return Response({"error": "Forbidden."}, status=403)
    return Response(product)


# ─── Stores ───────────────────────────────────────────────────────────────────

@extend_schema(tags=["Business"], summary="List stores", description="Returns all stores for admin/manager. Regular users see only their own stores.")
@api_view(["GET"])
@require_permission("stores", "read")
def stores_list(request):
    if check_permission(request.user, "stores", "read_all"):
        return Response({"stores": MOCK_STORES})
    owned = [s for s in MOCK_STORES if s["owner_id"] == request.user.id]
    return Response({"stores": owned})


@extend_schema(tags=["Business"], summary="Get a single store")
@api_view(["GET"])
@require_permission("stores", "read")
def store_detail(request, pk):
    store = next((s for s in MOCK_STORES if s["id"] == pk), None)
    if store is None:
        return Response({"error": "Store not found."}, status=404)
    if not check_permission(request.user, "stores", "read_all"):
        if store["owner_id"] != request.user.id:
            return Response({"error": "Forbidden."}, status=403)
    return Response(store)


# ─── Orders ───────────────────────────────────────────────────────────────────

@extend_schema(tags=["Business"], summary="List orders", description="Returns all orders for admin/manager. Regular users see only their own orders. Guests have no access.")
@api_view(["GET"])
@require_permission("orders", "read")
def orders_list(request):
    if check_permission(request.user, "orders", "read_all"):
        return Response({"orders": MOCK_ORDERS})
    owned = [o for o in MOCK_ORDERS if o["owner_id"] == request.user.id]
    return Response({"orders": owned})


@extend_schema(tags=["Business"], summary="Get a single order")
@api_view(["GET"])
@require_permission("orders", "read")
def order_detail(request, pk):
    order = next((o for o in MOCK_ORDERS if o["id"] == pk), None)
    if order is None:
        return Response({"error": "Order not found."}, status=404)
    if not check_permission(request.user, "orders", "read_all"):
        if order["owner_id"] != request.user.id:
            return Response({"error": "Forbidden."}, status=403)
    return Response(order)
