from mcp.server.fastmcp import FastMCP
import json

mcp = FastMCP("Product Assistant")



# ---------------- FILE FUNCTIONS ----------------

def load_products():
    with open("products.json", "r", encoding="utf-8") as file:
        return json.load(file)


def save_products(products):
    with open("products.json", "w", encoding="utf-8") as file:
        json.dump(products, file, indent=4)


# ---------------- READ ALL PRODUCTS ----------------

@mcp.tool()
def list_products():
    """
    Returns all products.
    """
    return load_products()


# ---------------- GET SINGLE PRODUCT ----------------

@mcp.tool()
def get_product(product_name: str):
    """
    Returns complete product information.
    """

    products = load_products()

    for product in products:

        if product["name"].lower() == product_name.lower():

            return product

    return {
        "status": "error",
        "message": "Product not found."
    }


# ---------------- ADD PRODUCT ----------------

@mcp.tool()
def add_product(
    name: str,
    price: int,
    stock: int,
    discount: str,
    combo_offer: str
):
    """
    Adds a new product.
    """

    products = load_products()

    for product in products:

        if product["name"].lower() == name.lower():

            return {
                "status": "error",
                "message": "Product already exists."
            }

    new_product = {
        "id": len(products) + 1,
        "name": name,
        "price": price,
        "stock": stock,
        "discount": discount,
        "combo_offer": combo_offer
    }

    products.append(new_product)

    save_products(products)

    return {
        "status": "success",
        "message": "Product added successfully.",
        "product": new_product
    }


# ---------------- UPDATE PRODUCT ----------------

@mcp.tool()
def update_product(
    product_name: str,
    price: int = None,
    stock: int = None,
    discount: str = None,
    combo_offer: str = None
):
    """
    Updates product information.
    """

    products = load_products()

    for product in products:

        if product["name"].lower() == product_name.lower():

            if price is not None:
                product["price"] = price

            if stock is not None:
                product["stock"] = stock

            if discount is not None:
                product["discount"] = discount

            if combo_offer is not None:
                product["combo_offer"] = combo_offer

            save_products(products)

            return {
                "status": "success",
                "message": "Product updated successfully.",
                "product": product
            }

    return {
        "status": "error",
        "message": "Product not found."
    }


# ---------------- DELETE PRODUCT ----------------

@mcp.tool()
def delete_product(product_name: str):
    """
    Deletes a product.
    """

    products = load_products()

    for product in products:

        if product["name"].lower() == product_name.lower():

            products.remove(product)

            save_products(products)

            return {
                "status": "success",
                "message": f"{product_name} deleted successfully."
            }

    return {
        "status": "error",
        "message": "Product not found."
    }


# ---------------- RUN MCP SERVER ----------------

if __name__ == "__main__":
    mcp.run(transport="streamable-http")