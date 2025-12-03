Software Requirements Specification:
Shopping Cart API (Microservice)
Document Version: 1.0 Date: 2025-11-07

1. Introduction
1.1 Purpose
This document specifies the requirements for a headless Shopping Cart API. This microservice is responsible for managing a user's shopping cart. It will allow client applications (e.g., a website or mobile app) to add, view, update, and remove items from a user's cart.

1.2 Scope
The API will provide endpoints to:

Add a product to a user's cart.

Update the quantity of a product in the cart.

Remove a product from the cart.

Retrieve the full contents of a user's cart.

Clear all items from a user's cart.

Features out of scope for this version:

User authentication (assumed to be handled by a separate Auth service).

Product catalog management (assumed to be handled by a separate Product service).

Checkout and payment processing.

Persistent carts for logged-out users (carts are tied to a userId).

1.3 User Classes
Client Application: Any front-end system (website, mobile app) that needs to manage a shopping cart.

Back-end Service: Other microservices (e.g., Checkout, Promotions) that may need to query the cart's contents.

2. Specific Requirements (API Endpoints)
The API must adhere to REST principles. All data payloads shall be in JSON format. The userId will be passed in the URL to identify the cart.

2.1 FR-API.1: Get Cart Contents
Endpoint: GET /cart/{userId}

Description: Retrieves all items currently in the specified user's cart.

Success Response (200 OK):

JSON

{
  "userId": "u-123",
  "items": [
    {
      "productId": "p-abc",
      "productName": "Example Widget",
      "quantity": 2,
      "pricePerUnit": 19.99
    },
    {
      "productId": "p-xyz",
      "productName": "Another Gadget",
      "quantity": 1,
      "pricePerUnit": 45.00
    }
  ],
  "totalPrice": 84.98
}
Error Response (404 Not Found): If the userId does not exist or the cart is empty.

2.2 FR-API.2: Add Item to Cart
Endpoint: POST /cart/{userId}/items

Description: Adds a new product to the cart. If the product already exists in the cart, it updates the quantity (see FR-API.3).

Request Body:

JSON

{
  "productId": "p-abc",
  "quantity": 1
}
Success Response (201 Created): Returns the full, updated cart contents (see FR-API.1 response format).

Error Response (400 Bad Request): If productId is missing or quantity is less than 1.

Error Response (404 Not Found): If the productId does not exist in the (external) Product service.

2.3 FR-API.3: Update Item Quantity
Endpoint: PUT /cart/{userId}/items/{productId}

Description: Updates the quantity of a specific product already in the cart.

Request Body:

JSON

{
  "quantity": 3
}
Success Response (200 OK): Returns the full, updated cart contents.

Error Response (400 Bad Request): If quantity is less than 1.

Error Response (404 Not Found): If the userId or productId is not found in the cart.

Business Rule: If quantity is set to 0, the item should be removed from the cart (equivalent to DELETE).

2.4 FR-API.4: Remove Item from Cart
Endpoint: DELETE /cart/{userId}/items/{productId}

Description: Removes a single product line item from the cart, regardless of quantity.

Success Response (200 OK): Returns the full, updated cart contents.

Error Response (404 Not Found): If the userId or productId is not found in the cart.

2.5 FR-API.5: Clear Cart
Endpoint: DELETE /cart/{userId}

Description: Removes all items from the specified user's cart.

Success Response (204 No Content): An empty body is returned.

3. Non-Functional Requirements (NFR)
NFR-1 (Performance): All GET requests must respond in under 150ms.

NFR-2 (Performance): All POST, PUT, and DELETE requests must respond in under 300ms.

NFR-3 (Security): All endpoints must be secured and require a valid API Key or JWT token (passed in the Authorization header).

NFR-4 (Statelessness): The API must be stateless. All information required to process a request must be in the request itself (URL, headers, body). No session data should be stored on the server.

NFR-5 (Data Validation): The API must validate all incoming data.

userId and productId must be non-empty strings.

quantity must be a positive integer.

4. Data Model (Conceptual)
The agent will need to manage data that logically maps to these structures.

Cart

userId (Primary Key, e.g., "u-123")

items (A list/array of CartItem objects)

lastModified (Timestamp)

CartItem

productId (e.g., "p-abc")

quantity (Integer)

(Note: productName and pricePerUnit are assumed to be fetched from a separate Product service at runtime and are not stored in the cart database itself, to prevent stale data).