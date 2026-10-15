"""
Cab booking automation for JARVIS using Playwright.

Supports Ola and Uber platforms with automated ride booking,
vehicle selection, and trip management.
"""

import asyncio
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from playwright.async_api import async_playwright, Browser, BrowserContext, Page


class CabPlatform(Enum):
    OLA = "ola"
    UBER = "uber"


class CabType(Enum):
    MINI = "mini"
    SEDAN = "sedan"
    SUV = "suv"
    PREMIUM = "premium"
    AUTO = "auto"
    BIKE = "bike"


@dataclass
class Location:
    name: str
    address: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None


@dataclass
class CabBooking:
    pickup: Location
    dropoff: Location
    cab_type: CabType
    scheduled_time: Optional[str] = None
    payment_method: str = "cash"


class CabBookingAutomation:
    """Automated cab booking for Ola and Uber."""
    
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
    
    async def book_ola(
        self,
        booking: CabBooking,
        phone_number: str
    ) -> Dict[str, str]:
        """Book cab on Ola."""
        try:
            await self._navigate_to_ola()
            await self._set_pickup_location_ola(booking.pickup)
            await self._set_dropoff_location_ola(booking.dropoff)
            await self._select_cab_type_ola(booking.cab_type)
            await self._schedule_ride_ola(booking.scheduled_time)
            await self._set_payment_method_ola(booking.payment_method)
            await self._confirm_booking_ola(phone_number)
            booking_id = await self._get_booking_confirmation_ola()
            
            return {
                "status": "success",
                "platform": "ola",
                "booking_id": booking_id,
                "message": f"Cab booked successfully on Ola. Booking ID: {booking_id}"
            }
        except Exception as e:
            self.logger.error(f"Ola booking failed: {e}")
            return {
                "status": "error",
                "platform": "ola",
                "error": str(e),
                "message": "Failed to book cab on Ola"
            }
    
    async def book_uber(
        self,
        booking: CabBooking,
        phone_number: str
    ) -> Dict[str, str]:
        """Book cab on Uber."""
        try:
            await self._navigate_to_uber()
            await self._set_pickup_location_uber(booking.pickup)
            await self._set_dropoff_location_uber(booking.dropoff)
            await self._select_cab_type_uber(booking.cab_type)
            await self._schedule_ride_uber(booking.scheduled_time)
            await self._set_payment_method_uber(booking.payment_method)
            await self._confirm_booking_uber(phone_number)
            booking_id = await self._get_booking_confirmation_uber()
            
            return {
                "status": "success",
                "platform": "uber",
                "booking_id": booking_id,
                "message": f"Cab booked successfully on Uber. Booking ID: {booking_id}"
            }
        except Exception as e:
            self.logger.error(f"Uber booking failed: {e}")
            return {
                "status": "error",
                "platform": "uber",
                "error": str(e),
                "message": "Failed to book cab on Uber"
            }
    
    async def _navigate_to_ola(self) -> None:
        """Navigate to Ola homepage."""
        await self.page.goto("https://www.olacabs.com/")
        await self.page.wait_for_load_state("networkidle")
        self.logger.info("Navigated to Ola homepage")
    
    async def _navigate_to_uber(self) -> None:
        """Navigate to Uber homepage."""
        await self.page.goto("https://www.uber.com/")
        await self.page.wait_for_load_state("networkidle")
        self.logger.info("Navigated to Uber homepage")
    
    async def _set_pickup_location_ola(self, pickup: Location) -> None:
        """Set pickup location on Ola."""
        try:
            pickup_input = await self.page.wait_for_selector('[data-testid="pickup-input"]', timeout=10000)
            await pickup_input.click()
            await pickup_input.fill(pickup.address)
            
            await self.page.wait_for_timeout(2000)
            
            first_suggestion = await self.page.query_selector('[data-testid="location-suggestion"]:first-child')
            if first_suggestion:
                await first_suggestion.click()
            
            await self.page.wait_for_timeout(2000)
            self.logger.info(f"Pickup location set on Ola: {pickup.address}")
        except Exception as e:
            self.logger.error(f"Failed to set pickup location on Ola: {e}")
            raise
    
    async def _set_pickup_location_uber(self, pickup: Location) -> None:
        """Set pickup location on Uber."""
        try:
            pickup_input = await self.page.wait_for_selector('[data-testid="pickup-input"]', timeout=10000)
            await pickup_input.click()
            await pickup_input.fill(pickup.address)
            
            await self.page.wait_for_timeout(2000)
            
            first_suggestion = await self.page.query_selector('[data-testid="location-suggestion"]:first-child')
            if first_suggestion:
                await first_suggestion.click()
            
            await self.page.wait_for_timeout(2000)
            self.logger.info(f"Pickup location set on Uber: {pickup.address}")
        except Exception as e:
            self.logger.error(f"Failed to set pickup location on Uber: {e}")
            raise
    
    async def _set_dropoff_location_ola(self, dropoff: Location) -> None:
        """Set dropoff location on Ola."""
        try:
            dropoff_input = await self.page.wait_for_selector('[data-testid="dropoff-input"]', timeout=10000)
            await dropoff_input.click()
            await dropoff_input.fill(dropoff.address)
            
            await self.page.wait_for_timeout(2000)
            
            first_suggestion = await self.page.query_selector('[data-testid="location-suggestion"]:first-child')
            if first_suggestion:
                await first_suggestion.click()
            
            await self.page.wait_for_timeout(2000)
            self.logger.info(f"Dropoff location set on Ola: {dropoff.address}")
        except Exception as e:
            self.logger.error(f"Failed to set dropoff location on Ola: {e}")
            raise
    
    async def _set_dropoff_location_uber(self, dropoff: Location) -> None:
        """Set dropoff location on Uber."""
        try:
            dropoff_input = await self.page.wait_for_selector('[data-testid="dropoff-input"]', timeout=10000)
            await dropoff_input.click()
            await dropoff_input.fill(dropoff.address)
            
            await self.page.wait_for_timeout(2000)
            
            first_suggestion = await self.page.query_selector('[data-testid="location-suggestion"]:first-child')
            if first_suggestion:
                await first_suggestion.click()
            
            await self.page.wait_for_timeout(2000)
            self.logger.info(f"Dropoff location set on Uber: {dropoff.address}")
        except Exception as e:
            self.logger.error(f"Failed to set dropoff location on Uber: {e}")
            raise
    
    async def _select_cab_type_ola(self, cab_type: CabType) -> None:
        """Select cab type on Ola."""
        try:
            cab_type_mapping = {
                CabType.MINI: "ola-micro",
                CabType.SEDAN: "ola-sedan",
                CabType.SUV: "ola-suv",
                CabType.PREMIUM: "ola-prime",
                CabType.AUTO: "ola-auto",
                CabType.BIKE: "ola-bike"
            }
            
            cab_selector = f'[data-testid="{cab_type_mapping.get(cab_type, "ola-micro")}"]'
            cab_element = await self.page.wait_for_selector(cab_selector, timeout=10000)
            await cab_element.click()
            
            await self.page.wait_for_timeout(1000)
            self.logger.info(f"Selected {cab_type.value} on Ola")
        except Exception as e:
            self.logger.error(f"Failed to select cab type on Ola: {e}")
            raise
    
    async def _select_cab_type_uber(self, cab_type: CabType) -> None:
        """Select cab type on Uber."""
        try:
            cab_type_mapping = {
                CabType.MINI: "uber-go",
                CabType.SEDAN: "uber-premier",
                CabType.SUV: "uber-xl",
                CabType.PREMIUM: "uber-comfort",
                CabType.AUTO: "uber-auto",
                CabType.BIKE: "uber-moto"
            }
            
            cab_selector = f'[data-testid="{cab_type_mapping.get(cab_type, "uber-go")}"]'
            cab_element = await self.page.wait_for_selector(cab_selector, timeout=10000)
            await cab_element.click()
            
            await self.page.wait_for_timeout(1000)
            self.logger.info(f"Selected {cab_type.value} on Uber")
        except Exception as e:
            self.logger.error(f"Failed to select cab type on Uber: {e}")
            raise
    
    async def _schedule_ride_ola(self, scheduled_time: Optional[str]) -> None:
        """Schedule ride on Ola if specified."""
        if scheduled_time:
            try:
                schedule_button = await self.page.wait_for_selector('[data-testid="schedule-ride"]', timeout=10000)
                await schedule_button.click()
                
                date_input = await self.page.wait_for_selector('[data-testid="schedule-date"]', timeout=10000)
                await date_input.fill(scheduled_time.split()[0])
                
                time_input = await self.page.wait_for_selector('[data-testid="schedule-time"]', timeout=10000)
                await time_input.fill(scheduled_time.split()[1])
                
                confirm_button = await self.page.wait_for_selector('[data-testid="confirm-schedule"]', timeout=10000)
                await confirm_button.click()
                
                await self.page.wait_for_timeout(1000)
                self.logger.info(f"Ride scheduled on Ola for {scheduled_time}")
            except Exception as e:
                self.logger.error(f"Failed to schedule ride on Ola: {e}")
                raise
    
    async def _schedule_ride_uber(self, scheduled_time: Optional[str]) -> None:
        """Schedule ride on Uber if specified."""
        if scheduled_time:
            try:
                schedule_button = await self.page.wait_for_selector('[data-testid="schedule-ride"]', timeout=10000)
                await schedule_button.click()
                
                date_input = await self.page.wait_for_selector('[data-testid="schedule-date"]', timeout=10000)
                await date_input.fill(scheduled_time.split()[0])
                
                time_input = await self.page.wait_for_selector('[data-testid="schedule-time"]', timeout=10000)
                await time_input.fill(scheduled_time.split()[1])
                
                confirm_button = await self.page.wait_for_selector('[data-testid="confirm-schedule"]', timeout=10000)
                await confirm_button.click()
                
                await self.page.wait_for_timeout(1000)
                self.logger.info(f"Ride scheduled on Uber for {scheduled_time}")
            except Exception as e:
                self.logger.error(f"Failed to schedule ride on Uber: {e}")
                raise
    
    async def _set_payment_method_ola(self, payment_method: str) -> None:
        """Set payment method on Ola."""
        try:
            payment_button = await self.page.wait_for_selector('[data-testid="payment-method"]', timeout=10000)
            await payment_button.click()
            
            payment_option = f'[data-testid="payment-{payment_method.lower()}"]'
            payment_element = await self.page.wait_for_selector(payment_option, timeout=10000)
            await payment_element.click()
            
            await self.page.wait_for_timeout(1000)
            self.logger.info(f"Payment method set on Ola: {payment_method}")
        except Exception as e:
            self.logger.error(f"Failed to set payment method on Ola: {e}")
            raise
    
    async def _set_payment_method_uber(self, payment_method: str) -> None:
        """Set payment method on Uber."""
        try:
            payment_button = await self.page.wait_for_selector('[data-testid="payment-method"]', timeout=10000)
            await payment_button.click()
            
            payment_option = f'[data-testid="payment-{payment_method.lower()}"]'
            payment_element = await self.page.wait_for_selector(payment_option, timeout=10000)
            await payment_element.click()
            
            await self.page.wait_for_timeout(1000)
            self.logger.info(f"Payment method set on Uber: {payment_method}")
        except Exception as e:
            self.logger.error(f"Failed to set payment method on Uber: {e}")
            raise
    
    async def _confirm_booking_ola(self, phone_number: str) -> None:
        """Confirm booking on Ola."""
        try:
            phone_input = await self.page.wait_for_selector('[data-testid="phone-number"]', timeout=10000)
            await phone_input.fill(phone_number)
            
            confirm_button = await self.page.wait_for_selector('[data-testid="confirm-booking"]', timeout=10000)
            await confirm_button.click()
            
            await self.page.wait_for_timeout(2000)
            self.logger.info("Booking confirmed on Ola")
        except Exception as e:
            self.logger.error(f"Failed to confirm booking on Ola: {e}")
            raise
    
    async def _confirm_booking_uber(self, phone_number: str) -> None:
        """Confirm booking on Uber."""
        try:
            phone_input = await self.page.wait_for_selector('[data-testid="phone-number"]', timeout=10000)
            await phone_input.fill(phone_number)
            
            confirm_button = await self.page.wait_for_selector('[data-testid="confirm-booking"]', timeout=10000)
            await confirm_button.click()
            
            await self.page.wait_for_timeout(2000)
            self.logger.info("Booking confirmed on Uber")
        except Exception as e:
            self.logger.error(f"Failed to confirm booking on Uber: {e}")
            raise
    
    async def _get_booking_confirmation_ola(self) -> str:
        """Get booking confirmation from Ola."""
        try:
            await self.page.wait_for_timeout(5000)
            
            booking_confirmation = await self.page.query_selector('[data-testid="booking-confirmation"]')
            if booking_confirmation:
                booking_id_element = await booking_confirmation.query_selector('[data-testid="booking-id"]')
                if booking_id_element:
                    booking_id = await booking_id_element.text_content()
                    self.logger.info(f"Booking confirmed on Ola with ID: {booking_id}")
                    return booking_id
            
            return "BOOKING_CONFIRMED"
        except Exception as e:
            self.logger.error(f"Failed to get booking confirmation from Ola: {e}")
            raise
    
    async def _get_booking_confirmation_uber(self) -> str:
        """Get booking confirmation from Uber."""
        try:
            await self.page.wait_for_timeout(5000)
            
            booking_confirmation = await self.page.query_selector('[data-testid="booking-confirmation"]')
            if booking_confirmation:
                booking_id_element = await booking_confirmation.query_selector('[data-testid="booking-id"]')
                if booking_id_element:
                    booking_id = await booking_id_element.text_content()
                    self.logger.info(f"Booking confirmed on Uber with ID: {booking_id}")
                    return booking_id
            
            return "BOOKING_CONFIRMED"
        except Exception as e:
            self.logger.error(f"Failed to get booking confirmation from Uber: {e}")
            raise
    
    async def cancel_ride_ola(self, booking_id: str) -> Dict[str, str]:
        """Cancel ride on Ola."""
        try:
            await self._navigate_to_ola()
            
            rides_button = await self.page.wait_for_selector('[data-testid="my-rides"]', timeout=10000)
            await rides_button.click()
            
            ride_element = await self.page.wait_for_selector(f'[data-testid="ride-{booking_id}"]', timeout=10000)
            await ride_element.click()
            
            cancel_button = await self.page.wait_for_selector('[data-testid="cancel-ride"]', timeout=10000)
            await cancel_button.click()
            
            confirm_cancel = await self.page.wait_for_selector('[data-testid="confirm-cancel"]', timeout=10000)
            await confirm_cancel.click()
            
            await self.page.wait_for_timeout(3000)
            
            return {
                "status": "success",
                "platform": "ola",
                "booking_id": booking_id,
                "message": f"Ride cancelled successfully on Ola. Booking ID: {booking_id}"
            }
        except Exception as e:
            self.logger.error(f"Failed to cancel ride on Ola: {e}")
            return {
                "status": "error",
                "platform": "ola",
                "booking_id": booking_id,
                "error": str(e),
                "message": "Failed to cancel ride on Ola"
            }
    
    async def cancel_ride_uber(self, booking_id: str) -> Dict[str, str]:
        """Cancel ride on Uber."""
        try:
            await self._navigate_to_uber()
            
            rides_button = await self.page.wait_for_selector('[data-testid="my-rides"]', timeout=10000)
            await rides_button.click()
            
            ride_element = await self.page.wait_for_selector(f'[data-testid="ride-{booking_id}"]', timeout=10000)
            await ride_element.click()
            
            cancel_button = await self.page.wait_for_selector('[data-testid="cancel-ride"]', timeout=10000)
            await cancel_button.click()
            
            confirm_cancel = await self.page.wait_for_selector('[data-testid="confirm-cancel"]', timeout=10000)
            await confirm_cancel.click()
            
            await self.page.wait_for_timeout(3000)
            
            return {
                "status": "success",
                "platform": "uber",
                "booking_id": booking_id,
                "message": f"Ride cancelled successfully on Uber. Booking ID: {booking_id}"
            }
        except Exception as e:
            self.logger.error(f"Failed to cancel ride on Uber: {e}")
            return {
                "status": "error",
                "platform": "uber",
                "booking_id": booking_id,
                "error": str(e),
                "message": "Failed to cancel ride on Uber"
            }


async def main():
    """Example usage of cab booking automation."""
    logging.basicConfig(level=logging.INFO)
    
    automation = CabBookingAutomation()
    await automation.initialize(headless=False)
    
    try:
        pickup = Location(
            name="Home",
            address="123 Main Street, Bangalore, Karnataka 560001"
        )
        
        dropoff = Location(
            name="Office",
            address="456 Brigade Road, Bangalore, Karnataka 560025"
        )
        
        booking = CabBooking(
            pickup=pickup,
            dropoff=dropoff,
            cab_type=CabType.SEDAN,
            payment_method="cash"
        )
        
        result = await automation.book_ola(
            booking=booking,
            phone_number="9876543210"
        )
        
        print(f"Booking result: {result}")
        
    finally:
        await automation.close()


if __name__ == "__main__":
    asyncio.run(main())
