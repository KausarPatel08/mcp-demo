import asyncio
import json
import os
import re
# Day 1 of learning GitHub Basics Command and more
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from groq import Groq

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

load_dotenv()

app = Flask(__name__)

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


# ---------------- MCP CLIENT ----------------

async def call_mcp(tool_name, arguments):

    async with streamable_http_client("http://127.0.0.1:8000/mcp") as (
        read_stream,
        write_stream,
        _,
    ):

        async with ClientSession(read_stream, write_stream) as session:

            await session.initialize()

            result = await session.call_tool(tool_name, arguments)

            print("MCP RESULT =", result)

            # If MCP returned structured JSON
            if result.structuredContent:
                return result.structuredContent

            # Otherwise return text
            if result.content:
                return result.content[0].text

            return None


# ---------------- HOME ----------------

@app.route("/")
def home():
    return render_template("index.html")


# ---------------- CHAT ----------------

@app.route("/chat", methods=["POST"])
def chat():

    message = request.json["message"]
    lower = message.lower()

    products = ["Laptop", "Mouse", "Keyboard"]

    # ---------------- ADD PRODUCT ----------------

    if lower.startswith("add product"):

        # Remove the leading "add product" instruction, keep only the fields
        fields_text = re.sub(
            r"^add product\s*", "", message, flags=re.IGNORECASE
        )

        # Split on known field labels regardless of whether they're on
        # the same line or separate lines (e.g. "Name: iPhone Price: 100 ...")
        label_pattern = r"(name|price|stock|discount|combo)\s*:\s*"
        parts = re.split(label_pattern, fields_text, flags=re.IGNORECASE)

        data = {}
        for i in range(1, len(parts) - 1, 2):
            key = parts[i].strip().lower()
            value = parts[i + 1].strip()
            data[key] = value

        required = ["name", "price", "stock", "discount", "combo"]

        for field in required:
            if field not in data:
                return jsonify({
                    "reply": f"Missing field: {field}"
                })

        try:
            price = int(data["price"])
            stock = int(data["stock"])
        except ValueError:
            return jsonify({
                "reply": "Price and stock must be numbers."
            })

        try:
            result = asyncio.run(
                call_mcp(
                    "add_product",
                    {
                        "name": data["name"],
                        "price": price,
                        "stock": stock,
                        "discount": data["discount"],
                        "combo_offer": data["combo"]
                    }
                )
            )
        except Exception as e:
            return jsonify(
                {"reply": f"Sorry, I couldn't add that product right now ({e})."}
            ), 500

        return jsonify({
            "reply": str(result)
        })

    # ---------------- GET PRODUCT ----------------
    for product in products:

        if product.lower() in lower:

            try:
                response = asyncio.run(
                    call_mcp(
                        "get_product",
                        {"product_name": product}
                    )
                )
            except Exception as e:
                return jsonify(
                    {"reply": f"Sorry, I couldn't fetch that product right now ({e})."}
                ), 500

            product_data = json.dumps(response, indent=4)

            prompt = f"""
You are an AI shopping assistant.

Answer ONLY using the product information below.

Product Information:
{product_data}

User Question:
{message}

If the answer is present in the product information,
answer naturally.

If not present, say:
"I don't have that information."
"""

            ai = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {
                        "role": "system",
                        "content": "Answer only using the provided product information."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            return jsonify(
                {"reply": ai.choices[0].message.content}
            )

    # ---------------- LIST PRODUCTS ----------------

    if "list" in lower or "products" in lower:

        try:
            response = asyncio.run(
                call_mcp("list_products", {})
            )
        except Exception as e:
            return jsonify(
                {"reply": f"Sorry, I couldn't fetch the product list right now ({e})."}
            ), 500

        return jsonify({"reply": response})

    # ---------------- NORMAL CHAT ----------------

    ai = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": "You are a helpful AI assistant."},
            {"role": "user", "content": message}
        ]
    )

    return jsonify({"reply": ai.choices[0].message.content})


if __name__ == "__main__":
    app.run(debug=True)
