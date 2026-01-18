from typing import Any, Dict, Optional

import httpx


class ShopifyClient:
    def __init__(self, settings):
        self.shop = settings.shopify_shop
        self.token = settings.shopify_access_token
        self.api_version = settings.shopify_api_version
        self.timeout_s = settings.request_timeout_s
        if self.shop:
            self.base_url = f"https://{self.shop}.myshopify.com/admin/api/{self.api_version}"
        else:
            self.base_url = ""

    def is_configured(self) -> bool:
        return bool(self.shop and self.token)

    async def get_order(self, order_id_or_name: str) -> Optional[Dict[str, Any]]:
        if not self.is_configured():
            return None

        value = order_id_or_name.strip()
        if value.startswith("#"):
            value = value[1:]

        if value.isdigit() and len(value) > 7:
            order = await self._get_order_by_id(value)
            if order:
                return order

        return await self._get_order_by_name(value)

    async def _get_order_by_id(self, order_id: str) -> Optional[Dict[str, Any]]:
        url = f"{self.base_url}/orders/{order_id}.json"
        headers = {"X-Shopify-Access-Token": self.token}
        params = {"status": "any"}

        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            response = await client.get(url, headers=headers, params=params)
            if response.status_code != 200:
                return None
            payload = response.json()

        order = payload.get("order")
        if not order:
            return None

        return _parse_rest_order(order)

    async def _get_order_by_name(self, order_name: str) -> Optional[Dict[str, Any]]:
        url = f"{self.base_url}/graphql.json"
        headers = {
            "X-Shopify-Access-Token": self.token,
            "Content-Type": "application/json",
        }
        query = """
        query OrderByName($query: String!) {
          orders(first: 1, query: $query) {
            edges {
              node {
                id
                name
                displayFulfillmentStatus
                displayFinancialStatus
                fulfillments(first: 1) {
                  trackingInfo {
                    number
                    url
                    company
                  }
                }
              }
            }
          }
        }
        """
        variables = {"query": f"name:#{order_name}"}

        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            response = await client.post(
                url,
                headers=headers,
                json={"query": query, "variables": variables},
            )
            if response.status_code != 200:
                return None
            payload = response.json()

        edges = payload.get("data", {}).get("orders", {}).get("edges", [])
        if not edges:
            return None

        node = edges[0].get("node", {})
        return _parse_graphql_order(node)


def _parse_graphql_order(node: Dict[str, Any]) -> Dict[str, Any]:
    tracking_url = None
    fulfillments = node.get("fulfillments") or []
    if fulfillments:
        tracking_info = (fulfillments[0] or {}).get("trackingInfo") or []
        if tracking_info:
            tracking_url = tracking_info[0].get("url")

    status = node.get("displayFulfillmentStatus") or node.get("displayFinancialStatus") or "processing"

    return {
        "order_id": node.get("name") or node.get("id"),
        "status": status,
        "estimated_delivery": None,
        "tracking_url": tracking_url,
    }


def _parse_rest_order(order: Dict[str, Any]) -> Dict[str, Any]:
    tracking_url = None
    fulfillments = order.get("fulfillments") or []
    if fulfillments:
        tracking_url = fulfillments[0].get("tracking_url")

    status = order.get("fulfillment_status") or order.get("financial_status") or "processing"

    return {
        "order_id": order.get("name") or str(order.get("id")),
        "status": status,
        "estimated_delivery": None,
        "tracking_url": tracking_url,
    }