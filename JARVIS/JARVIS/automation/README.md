"""
README for JARVIS Automation Module - Step 11

This module provides automated food ordering and cab booking capabilities for JARVIS AI assistant.

## Features

### Food Ordering (food_order.py)
- **Platforms Supported**: Swiggy, Zomato
- **Functionality**:
  - Restaurant search and selection
  - Menu browsing and item selection
  - Cart management
  - Order placement with delivery details
  - Error handling and logging

### Cab Booking (cab_booking.py)
- **Platforms Supported**: Ola, Uber
- **Functionality**:
  - Pickup and dropoff location setting
  - Vehicle type selection (Mini, Sedan, SUV, Premium, Auto, Bike)
  - Ride scheduling
  - Payment method configuration
  - Booking confirmation and cancellation
  - Error handling and logging

## Dependencies

The modules require the following Python packages:
- playwright (for web automation)
- asyncio (for asynchronous operations)
- logging (for error tracking)
- dataclasses, enum (for data structures)

## Usage Examples

### Food Ordering
```python
from automation.food_order import FoodOrderAutomation, OrderItem, DeliveryAddress

automation = FoodOrderAutomation()
await automation.initialize(headless=True)

address = DeliveryAddress(
    street="123 Main Street",
    city="Bangalore", 
    state="Karnataka",
    postal_code="560001"
)

items = [OrderItem(name="Pizza", quantity=1)]

result = await automation.order_swiggy(
    food_query="pizza",
    delivery_address=address,
    phone_number="9876543210",
    items=items
)
```

### Cab Booking
```python
from automation.cab_booking import CabBookingAutomation, CabBooking, Location, CabType

automation = CabBookingAutomation()
await automation.initialize(headless=True)

pickup = Location(name="Home", address="123 Main Street, Bangalore")
dropoff = Location(name="Office", address="456 Brigade Road, Bangalore")

booking = CabBooking(
    pickup=pickup,
    dropoff=dropoff,
    cab_type=CabType.SEDAN,
    payment_method="cash"
)

result = await automation.book_ola(booking=booking, phone_number="9876543210")
```

## Implementation Notes

1. **Browser Automation**: Uses Playwright for reliable web automation
2. **Error Handling**: Comprehensive error handling with detailed logging
3. **Async Operations**: All operations are asynchronous for better performance
4. **Data Structures**: Uses dataclasses for clean data management
5. **Platform Support**: Modular design allows easy addition of new platforms

## Testing

Run the test script to verify module structure:
```bash
cd automation
python test_automation.py
```

## Setup Requirements

1. Install Playwright: `pip install playwright`
2. Install browser binaries: `playwright install`
3. Ensure proper network connectivity for accessing food/cab platforms

## Security Considerations

- Phone numbers and addresses are handled as sensitive data
- Browser sessions are properly closed after operations
- No credentials are stored in the code
- All operations are logged for audit purposes

## Integration with JARVIS

These modules can be integrated into the main JARVIS system through:
- Voice commands for natural language interaction
- Smart task scheduling for automated ordering
- Memory system for storing user preferences
- API integration for real-time status updates

## Future Enhancements

- Support for additional food delivery platforms
- Integration with digital wallets
- Real-time order tracking
- User preference learning
- Multi-language support
- Mobile app integration
