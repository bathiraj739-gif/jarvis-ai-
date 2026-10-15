"""
Food ordering automation for JARVIS using Playwright.

Supports Swiggy and Zomato platforms with automated restaurant selection,
menu browsing, and order placement.
"""

import asyncio
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from playwright.async_api import async_playwright, Browser, BrowserContext, Page


class FoodPlatform(Enum):
    SWIGGY = "swiggy"
    ZOMATO = "zomato"


@dataclass
class OrderItem:
    name: str
    quantity: int
    price: Optional[float] = None
    customizations: Optional[List[str]] = None


@dataclass
class DeliveryAddress:
    street: str
    city: str
    state: str
    postal_code: str
    landmark: Optional[str] = None


class FoodOrderAutomation:
    """Automated food ordering for Swiggy and Zomato."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        
    async def initialize(self, headless: bool = True) -> None:
        """Initialize Playwright browser instance."""
        try:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(headless=headless)
            self.context = await self.browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
            self.page = await self.context.new_page()
            self.logger.info("Browser initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize browser: {e}")
            raise
    
    async def close(self) -> None:
        """Close browser and cleanup resources."""
        try:
            if self.page:
                await self.page.close()
            if self.context:
                await self.context.close()
            if self.browser:
                await self.browser.close()
            if hasattr(self, 'playwright'):
                await self.playwright.stop()
            self.logger.info("Browser closed successfully")
        except Exception as e:
            self.logger.error(f"Error closing browser: {e}")
    
    async def order_swiggy(
        self,
        food_query: str,
        delivery_address: DeliveryAddress,
        phone_number: str,
        items: List[OrderItem]
    ) -> Dict[str, str]:
        """Order food from Swiggy."""
        try:
            await self._navigate_to_swiggy()
            await self._set_location_swiggy(delivery_address)
            restaurant_url = await self._search_restaurant_swiggy(food_query)
            await self._navigate_to_restaurant_swiggy(restaurant_url)
            await self._add_items_to_cart_swiggy(items)
            await self._proceed_to_checkout_swiggy()
            await self._set_delivery_details_swiggy(delivery_address, phone_number)
            order_id = await self._place_order_swiggy()
            
            return {
                "status": "success",
                "platform": "swiggy",
                "order_id": order_id,
                "message": f"Order placed successfully on Swiggy. Order ID: {order_id}"
            }
        except Exception as e:
            self.logger.error(f"Swiggy order failed: {e}")
            return {
                "status": "error",
                "platform": "swiggy",
                "error": str(e),
                "message": "Failed to place order on Swiggy"
            }
    
    async def order_zomato(
        self,
        food_query: str,
        delivery_address: DeliveryAddress,
        phone_number: str,
        items: List[OrderItem]
    ) -> Dict[str, str]:
        """Order food from Zomato."""
        try:
            await self._navigate_to_zomato()
            await self._set_location_zomato(delivery_address)
            restaurant_url = await self._search_restaurant_zomato(food_query)
            await self._navigate_to_restaurant_zomato(restaurant_url)
            await self._add_items_to_cart_zomato(items)
            await self._proceed_to_checkout_zomato()
            await self._set_delivery_details_zomato(delivery_address, phone_number)
            order_id = await self._place_order_zomato()
            
            return {
                "status": "success",
                "platform": "zomato",
                "order_id": order_id,
                "message": f"Order placed successfully on Zomato. Order ID: {order_id}"
            }
        except Exception as e:
            self.logger.error(f"Zomato order failed: {e}")
            return {
                "status": "error",
                "platform": "zomato",
                "error": str(e),
                "message": "Failed to place order on Zomato"
            }
    
    async def _navigate_to_swiggy(self) -> None:
        """Navigate to Swiggy homepage."""
        await self.page.goto("https://www.swiggy.com/")
        await self.page.wait_for_load_state("networkidle")
        self.logger.info("Navigated to Swiggy homepage")
    
    async def _navigate_to_zomato(self) -> None:
        """Navigate to Zomato homepage."""
        await self.page.goto("https://www.zomato.com/")
        await self.page.wait_for_load_state("networkidle")
        self.logger.info("Navigated to Zomato homepage")
    
    async def _set_location_swiggy(self, address: DeliveryAddress) -> None:
        """Set delivery location on Swiggy."""
        try:
            location_input = await self.page.wait_for_selector('[data-testid="location-input"]', timeout=10000)
            await location_input.click()
            await location_input.fill(f"{address.street}, {address.city}")
            
            await self.page.wait_for_timeout(2000)
            
            first_suggestion = await self.page.query_selector('[data-testid="location-suggestion"]:first-child')
            if first_suggestion:
                await first_suggestion.click()
            
            await self.page.wait_for_timeout(3000)
            self.logger.info(f"Location set on Swiggy: {address.street}, {address.city}")
        except Exception as e:
            self.logger.error(f"Failed to set location on Swiggy: {e}")
            raise
    
    async def _set_location_zomato(self, address: DeliveryAddress) -> None:
        """Set delivery location on Zomato."""
        try:
            location_input = await self.page.wait_for_selector('[data-testid="location-search"]', timeout=10000)
            await location_input.click()
            await location_input.fill(f"{address.street}, {address.city}")
            
            await self.page.wait_for_timeout(2000)
            
            first_suggestion = await self.page.query_selector('[data-testid="location-suggestion"]:first-child')
            if first_suggestion:
                await first_suggestion.click()
            
            await self.page.wait_for_timeout(3000)
            self.logger.info(f"Location set on Zomato: {address.street}, {address.city}")
        except Exception as e:
            self.logger.error(f"Failed to set location on Zomato: {e}")
            raise
    
    async def _search_restaurant_swiggy(self, food_query: str) -> str:
        """Search for restaurant on Swiggy and return restaurant URL."""
        try:
            search_input = await self.page.wait_for_selector('[data-testid="search-input"]', timeout=10000)
            await search_input.click()
            await search_input.fill(food_query)
            await search_input.press("Enter")
            
            await self.page.wait_for_timeout(3000)
            
            first_restaurant = await self.page.query_selector('[data-testid="restaurant-card"]:first-child a')
            if first_restaurant:
                restaurant_url = await first_restaurant.get_attribute("href")
                return restaurant_url
            else:
                raise Exception("No restaurants found")
        except Exception as e:
            self.logger.error(f"Failed to search restaurant on Swiggy: {e}")
            raise
    
    async def _search_restaurant_zomato(self, food_query: str) -> str:
        """Search for restaurant on Zomato and return restaurant URL."""
        try:
            search_input = await self.page.wait_for_selector('[data-testid="search-input"]', timeout=10000)
            await search_input.click()
            await search_input.fill(food_query)
            await search_input.press("Enter")
            
            await self.page.wait_for_timeout(3000)
            
            first_restaurant = await self.page.query_selector('[data-testid="restaurant-card"]:first-child a')
            if first_restaurant:
                restaurant_url = await first_restaurant.get_attribute("href")
                return restaurant_url
            else:
                raise Exception("No restaurants found")
        except Exception as e:
            self.logger.error(f"Failed to search restaurant on Zomato: {e}")
            raise
    
    async def _navigate_to_restaurant_swiggy(self, restaurant_url: str) -> None:
        """Navigate to restaurant page on Swiggy."""
        await self.page.goto(f"https://www.swiggy.com{restaurant_url}")
        await self.page.wait_for_load_state("networkidle")
        self.logger.info("Navigated to restaurant page on Swiggy")
    
    async def _navigate_to_restaurant_zomato(self, restaurant_url: str) -> None:
        """Navigate to restaurant page on Zomato."""
        if not restaurant_url.startswith("http"):
            restaurant_url = f"https://www.zomato.com{restaurant_url}"
        await self.page.goto(restaurant_url)
        await self.page.wait_for_load_state("networkidle")
        self.logger.info("Navigated to restaurant page on Zomato")
    
    async def _add_items_to_cart_swiggy(self, items: List[OrderItem]) -> None:
        """Add items to cart on Swiggy."""
        for item in items:
            try:
                item_elements = await self.page.query_selector_all('[data-testid="menu-item"]')
                for element in item_elements:
                    item_name = await element.query_selector('[data-testid="item-name"]')
                    if item_name:
                        name_text = await item_name.text_content()
                        if item.name.lower() in name_text.lower():
                            add_button = await element.query_selector('[data-testid="add-button"]')
                            if add_button:
                                await add_button.click()
                                await self.page.wait_for_timeout(1000)
                                
                                for _ in range(item.quantity - 1):
                                    increase_button = await element.query_selector('[data-testid="increase-quantity"]')
                                    if increase_button:
                                        await increase_button.click()
                                        await self.page.wait_for_timeout(500)
                                break
                
                self.logger.info(f"Added {item.quantity}x {item.name} to cart on Swiggy")
            except Exception as e:
                self.logger.error(f"Failed to add {item.name} to cart on Swiggy: {e}")
    
    async def _add_items_to_cart_zomato(self, items: List[OrderItem]) -> None:
        """Add items to cart on Zomato."""
        for item in items:
            try:
                item_elements = await self.page.query_selector_all('[data-testid="menu-item"]')
                for element in item_elements:
                    item_name = await element.query_selector('[data-testid="item-name"]')
                    if item_name:
                        name_text = await item_name.text_content()
                        if item.name.lower() in name_text.lower():
                            add_button = await element.query_selector('[data-testid="add-button"]')
                            if add_button:
                                await add_button.click()
                                await self.page.wait_for_timeout(1000)
                                
                                for _ in range(item.quantity - 1):
                                    increase_button = await element.query_selector('[data-testid="increase-quantity"]')
                                    if increase_button:
                                        await increase_button.click()
                                        await self.page.wait_for_timeout(500)
                                break
                
                self.logger.info(f"Added {item.quantity}x {item.name} to cart on Zomato")
            except Exception as e:
                self.logger.error(f"Failed to add {item.name} to cart on Zomato: {e}")
    
    async def _proceed_to_checkout_swiggy(self) -> None:
        """Proceed to checkout on Swiggy."""
        checkout_button = await self.page.wait_for_selector('[data-testid="checkout-button"]', timeout=10000)
        await checkout_button.click()
        await self.page.wait_for_timeout(2000)
        self.logger.info("Proceeded to checkout on Swiggy")
    
    async def _proceed_to_checkout_zomato(self) -> None:
        """Proceed to checkout on Zomato."""
        checkout_button = await self.page.wait_for_selector('[data-testid="checkout-button"]', timeout=10000)
        await checkout_button.click()
        await self.page.wait_for_timeout(2000)
        self.logger.info("Proceeded to checkout on Zomato")
    
    async def _set_delivery_details_swiggy(self, address: DeliveryAddress, phone_number: str) -> None:
        """Set delivery details on Swiggy."""
        try:
            address_input = await self.page.wait_for_selector('[data-testid="delivery-address"]', timeout=10000)
            await address_input.fill(f"{address.street}, {address.city}, {address.state} - {address.postal_code}")
            
            phone_input = await self.page.wait_for_selector('[data-testid="phone-number"]', timeout=10000)
            await phone_input.fill(phone_number)
            
            await self.page.wait_for_timeout(1000)
            self.logger.info("Delivery details set on Swiggy")
        except Exception as e:
            self.logger.error(f"Failed to set delivery details on Swiggy: {e}")
            raise
    
    async def _set_delivery_details_zomato(self, address: DeliveryAddress, phone_number: str) -> None:
        """Set delivery details on Zomato."""
        try:
            address_input = await self.page.wait_for_selector('[data-testid="delivery-address"]', timeout=10000)
            await address_input.fill(f"{address.street}, {address.city}, {address.state} - {address.postal_code}")
            
            phone_input = await self.page.wait_for_selector('[data-testid="phone-number"]', timeout=10000)
            await phone_input.fill(phone_number)
            
            await self.page.wait_for_timeout(1000)
            self.logger.info("Delivery details set on Zomato")
        except Exception as e:
            self.logger.error(f"Failed to set delivery details on Zomato: {e}")
            raise
    
    async def _place_order_swiggy(self) -> str:
        """Place order on Swiggy and return order ID."""
        try:
            place_order_button = await self.page.wait_for_selector('[data-testid="place-order-button"]', timeout=10000)
            await place_order_button.click()
            
            await self.page.wait_for_timeout(5000)
            
            order_confirmation = await self.page.query_selector('[data-testid="order-confirmation"]')
            if order_confirmation:
                order_id_element = await order_confirmation.query_selector('[data-testid="order-id"]')
                if order_id_element:
                    order_id = await order_id_element.text_content()
                    self.logger.info(f"Order placed on Swiggy with ID: {order_id}")
                    return order_id
            
            return "ORDER_PLACED"
        except Exception as e:
            self.logger.error(f"Failed to place order on Swiggy: {e}")
            raise
    
    async def _place_order_zomato(self) -> str:
        """Place order on Zomato and return order ID."""
        try:
            place_order_button = await self.page.wait_for_selector('[data-testid="place-order-button"]', timeout=10000)
            await place_order_button.click()
            
            await self.page.wait_for_timeout(5000)
            
            order_confirmation = await self.page.query_selector('[data-testid="order-confirmation"]')
            if order_confirmation:
                order_id_element = await order_confirmation.query_selector('[data-testid="order-id"]')
                if order_id_element:
                    order_id = await order_id_element.text_content()
                    self.logger.info(f"Order placed on Zomato with ID: {order_id}")
                    return order_id
            
            return "ORDER_PLACED"
        except Exception as e:
            self.logger.error(f"Failed to place order on Zomato: {e}")
            raise


async def main():
    """Example usage of food ordering automation."""
    logging.basicConfig(level=logging.INFO)
    
    automation = FoodOrderAutomation()
    await automation.initialize(headless=False)
    
    try:
        address = DeliveryAddress(
            street="123 Main Street",
            city="Bangalore",
            state="Karnataka",
            postal_code="560001"
        )
        
        items = [
            OrderItem(name="Pizza", quantity=1),
            OrderItem(name="Burger", quantity=2)
        ]
        
        result = await automation.order_swiggy(
            food_query="pizza",
            delivery_address=address,
            phone_number="9876543210",
            items=items
        )
        
        print(f"Order result: {result}")
        
    finally:
        await automation.close()


if __name__ == "__main__":
    asyncio.run(main())
