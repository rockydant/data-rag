#!/usr/bin/env python3
"""
Shopify Data Sync Script for Onyx
Exports Shopify products, orders, and customer data to Onyx for RAG indexing.
"""

import os
import json
import requests
import argparse
from datetime import datetime
from typing import Dict, List, Any

class ShopifySync:
    def __init__(self, shop_domain: str, access_token: str, onyx_api_url: str = "http://localhost:8081"):
        self.shop_domain = shop_domain
        self.access_token = access_token
        self.onyx_api_url = onyx_api_url
        self.headers = {
            "X-Shopify-Access-Token": access_token,
            "Content-Type": "application/json"
        }
    
    def get_shopify_data(self, endpoint: str, params: Dict = None) -> List[Dict]:
        """Fetch data from Shopify API"""
        url = f"https://{self.shop_domain}.myshopify.com/admin/api/2023-10/{endpoint}"
        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()
        return response.json().get(endpoint.split('/')[-1], [])
    
    def send_to_onyx(self, title: str, content: str, metadata: Dict) -> bool:
        """Send document to Onyx for indexing"""
        try:
            response = requests.post(
                f"{self.onyx_api_url}/api/documents",
                json={
                    "title": title,
                    "content": content,
                    "source": "shopify",
                    "metadata": metadata
                }
            )
            response.raise_for_status()
            return True
        except Exception as e:
            print(f"Error sending to Onyx: {e}")
            return False
    
    def sync_products(self):
        """Sync Shopify products to Onyx"""
        print("Syncing products...")
        products = self.get_shopify_data("products.json")
        
        for product in products:
            # Create rich content for RAG
            content = f"""
Product: {product['title']}
Description: {product.get('body_html', '')}
Vendor: {product.get('vendor', '')}
Product Type: {product.get('product_type', '')}
Tags: {', '.join(product.get('tags', '').split(','))}
Created: {product['created_at']}
Updated: {product['updated_at']}

Variants:
"""
            
            for variant in product.get('variants', []):
                content += f"""
- {variant['title']}: ${variant['price']}
  SKU: {variant.get('sku', 'N/A')}
  Inventory: {variant.get('inventory_quantity', 0)}
"""
            
            metadata = {
                "type": "product",
                "id": product['id'],
                "handle": product['handle'],
                "vendor": product.get('vendor'),
                "product_type": product.get('product_type'),
                "tags": product.get('tags', '').split(','),
                "created_at": product['created_at'],
                "updated_at": product['updated_at']
            }
            
            self.send_to_onyx(
                title=f"Product: {product['title']}",
                content=content,
                metadata=metadata
            )
        
        print(f"Synced {len(products)} products")
    
    def sync_orders(self, limit: int = 100):
        """Sync recent Shopify orders to Onyx"""
        print("Syncing orders...")
        orders = self.get_shopify_data("orders.json", {"limit": limit, "status": "any"})
        
        for order in orders:
            content = f"""
Order #{order['name']}
Customer: {order.get('customer', {}).get('email', 'Guest')}
Total: ${order['total_price']}
Currency: {order['currency']}
Status: {order['financial_status']}
Created: {order['created_at']}

Line Items:
"""
            
            for item in order.get('line_items', []):
                content += f"""
- {item['title']} x{item['quantity']} = ${item['price']}
"""
            
            metadata = {
                "type": "order",
                "id": order['id'],
                "order_number": order['name'],
                "customer_email": order.get('customer', {}).get('email'),
                "total_price": order['total_price'],
                "currency": order['currency'],
                "status": order['financial_status'],
                "created_at": order['created_at']
            }
            
            self.send_to_onyx(
                title=f"Order: {order['name']}",
                content=content,
                metadata=metadata
            )
        
        print(f"Synced {len(orders)} orders")
    
    def sync_customers(self, limit: int = 100):
        """Sync Shopify customers to Onyx"""
        print("Syncing customers...")
        customers = self.get_shopify_data("customers.json", {"limit": limit})
        
        for customer in customers:
            content = f"""
Customer: {customer.get('first_name', '')} {customer.get('last_name', '')}
Email: {customer.get('email', '')}
Phone: {customer.get('phone', '')}
Total Spent: ${customer.get('total_spent', '0')}
Orders Count: {customer.get('orders_count', 0)}
Created: {customer['created_at']}
Updated: {customer['updated_at']}

Addresses:
"""
            
            for address in customer.get('addresses', []):
                content += f"""
- {address.get('address1', '')} {address.get('address2', '')}
  {address.get('city', '')}, {address.get('province', '')} {address.get('zip', '')}
  {address.get('country', '')}
"""
            
            metadata = {
                "type": "customer",
                "id": customer['id'],
                "email": customer.get('email'),
                "total_spent": customer.get('total_spent', '0'),
                "orders_count": customer.get('orders_count', 0),
                "created_at": customer['created_at'],
                "updated_at": customer['updated_at']
            }
            
            self.send_to_onyx(
                title=f"Customer: {customer.get('first_name', '')} {customer.get('last_name', '')}",
                content=content,
                metadata=metadata
            )
        
        print(f"Synced {len(customers)} customers")

def main():
    parser = argparse.ArgumentParser(description="Sync Shopify data to Onyx")
    parser.add_argument("--shop-domain", required=True, help="Shopify shop domain (without .myshopify.com)")
    parser.add_argument("--access-token", required=True, help="Shopify access token")
    parser.add_argument("--onyx-api-url", default="http://localhost:8081", help="Onyx API URL")
    parser.add_argument("--sync-products", action="store_true", help="Sync products")
    parser.add_argument("--sync-orders", action="store_true", help="Sync orders")
    parser.add_argument("--sync-customers", action="store_true", help="Sync customers")
    parser.add_argument("--sync-all", action="store_true", help="Sync all data")
    
    args = parser.parse_args()
    
    sync = ShopifySync(args.shop_domain, args.access_token, args.onyx_api_url)
    
    if args.sync_all or args.sync_products:
        sync.sync_products()
    
    if args.sync_all or args.sync_orders:
        sync.sync_orders()
    
    if args.sync_all or args.sync_customers:
        sync.sync_customers()
    
    print("Sync completed!")

if __name__ == "__main__":
    main()
