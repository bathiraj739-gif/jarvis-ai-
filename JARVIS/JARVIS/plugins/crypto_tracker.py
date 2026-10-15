"""
Cryptocurrency tracking and price alert plugin for JARVIS.

Tracks cryptocurrency prices, provides portfolio management,
price alerts, and market analysis.
"""

import json
import time
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import requests
import random

try:
    from .plugin_loader import BasePlugin, PluginMetadata
except ImportError:
    from plugins.plugin_loader import BasePlugin, PluginMetadata


@dataclass
class CryptoHolding:
    """Represents a cryptocurrency holding."""
    symbol: str
    name: str
    amount: float
    purchase_price: float
    purchase_date: datetime


@dataclass
class PriceAlert:
    """Represents a price alert."""
    symbol: str
    target_price: float
    alert_type: str  # "above" or "below"
    active: bool
    created_at: datetime


class CryptoTrackerPlugin(BasePlugin):
    """Cryptocurrency tracking plugin for JARVIS."""
    
    def __init__(self):
        super().__init__()
        self.holdings: Dict[str, CryptoHolding] = {}
        self.price_alerts: Dict[str, PriceAlert] = {}
        self.price_cache: Dict[str, Dict[str, Any]] = {}
        self.supported_cryptos = {
            "BTC": "Bitcoin",
            "ETH": "Ethereum", 
            "BNB": "Binance Coin",
            "ADA": "Cardano",
            "SOL": "Solana",
            "XRP": "Ripple",
            "DOT": "Polkadot",
            "DOGE": "Dogecoin",
            "AVAX": "Avalanche",
            "MATIC": "Polygon"
        }
        self.last_update = None
        
    @property
    def metadata(self) -> PluginMetadata:
        """Return plugin metadata."""
        return PluginMetadata(
            name="Crypto Tracker",
            description="Track cryptocurrency prices, manage portfolio, set price alerts",
            version="1.0.0",
            author="JARVIS Team",
            trigger_words=[
                "crypto", "bitcoin", "ethereum", "btc", "eth",
                "price", "portfolio", "holdings", "investment",
                "crypto price", "bitcoin price", "ethereum price",
                "buy crypto", "sell crypto", "crypto alert",
                "market cap", "crypto market", "blockchain"
            ],
            dependencies=["requests"],
            enabled=True,
            priority=20
        )
    
    def initialize(self) -> bool:
        """Initialize the crypto tracker plugin."""
        try:
            super().initialize()
            self._setup_sample_holdings()
            self._update_prices()
            self.logger.info("Crypto Tracker plugin initialized")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize Crypto Tracker plugin: {e}")
            return False
    
    def execute(self, command: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute crypto tracking commands."""
        try:
            command_lower = command.lower()
            
            # Price queries
            if any(word in command_lower for word in ["price", "worth", "value"]):
                return self._handle_price_query(command)
            
            # Portfolio queries
            elif any(word in command_lower for word in ["portfolio", "holdings", "my crypto", "investment"]):
                return self._handle_portfolio_query(command)
            
            # Buy/sell commands
            elif any(word in command_lower for word in ["buy", "sell", "trade"]):
                return self._handle_trade_command(command)
            
            # Alert commands
            elif any(word in command_lower for word in ["alert", "notify", "watch"]):
                return self._handle_alert_command(command)
            
            # Market overview
            elif any(word in command_lower for word in ["market", "overview", "summary"]):
                return self._handle_market_overview(command)
            
            # Specific crypto queries
            elif any(symbol.lower() in command_lower for symbol in self.supported_cryptos.keys()):
                return self._handle_specific_crypto_query(command)
            
            else:
                return {
                    "status": "error",
                    "message": "Crypto command not recognized",
                    "suggestions": [
                        "bitcoin price",
                        "show my portfolio",
                        "buy 0.1 BTC",
                        "set alert for ETH above $2000",
                        "crypto market overview"
                    ]
                }
                
        except Exception as e:
            self.logger.error(f"Error executing crypto command: {e}")
            return {
                "status": "error",
                "message": f"Error tracking cryptocurrency: {str(e)}"
            }
    
    def _setup_sample_holdings(self):
        """Setup sample crypto holdings for demonstration."""
        self.holdings = {
            "BTC": CryptoHolding(
                symbol="BTC",
                name="Bitcoin",
                amount=0.5,
                purchase_price=45000.0,
                purchase_date=datetime.now() - timedelta(days=180)
            ),
            "ETH": CryptoHolding(
                symbol="ETH",
                name="Ethereum",
                amount=5.0,
                purchase_price=2800.0,
                purchase_date=datetime.now() - timedelta(days=120)
            ),
            "ADA": CryptoHolding(
                symbol="ADA",
                name="Cardano",
                amount=1000.0,
                purchase_price=1.2,
                purchase_date=datetime.now() - timedelta(days=90)
            )
        }
    
    def _update_prices(self):
        """Update cryptocurrency prices (mock implementation)."""
        try:
            # Mock price updates - in real implementation, this would call a crypto API
            base_prices = {
                "BTC": 65000.0,
                "ETH": 3500.0,
                "BNB": 600.0,
                "ADA": 1.8,
                "SOL": 150.0,
                "XRP": 0.6,
                "DOT": 8.5,
                "DOGE": 0.15,
                "AVAX": 40.0,
                "MATIC": 1.2
            }
            
            for symbol, base_price in base_prices.items():
                # Add some random variation
                variation = random.uniform(-0.05, 0.05)  # ±5% variation
                current_price = base_price * (1 + variation)
                
                # Calculate 24h change
                prev_price = self.price_cache.get(symbol, {}).get("price", current_price)
                change_24h = ((current_price - prev_price) / prev_price) * 100 if prev_price != current_price else 0
                
                self.price_cache[symbol] = {
                    "price": current_price,
                    "change_24h": change_24h,
                    "volume": random.uniform(1000000, 50000000),
                    "market_cap": current_price * random.uniform(19000000, 21000000),
                    "last_updated": datetime.now()
                }
            
            self.last_update = datetime.now()
            
        except Exception as e:
            self.logger.error(f"Error updating crypto prices: {e}")
    
    def _handle_price_query(self, command: str) -> Dict[str, Any]:
        """Handle price query commands."""
        command_lower = command.lower()
        
        # Check for specific crypto
        for symbol, name in self.supported_cryptos.items():
            if symbol.lower() in command_lower or name.lower() in command_lower:
                if symbol in self.price_cache:
                    price_data = self.price_cache[symbol]
                    return {
                        "status": "success",
                        "message": f"{name} ({symbol}) price: ${price_data['price']:,.2f}",
                        "crypto": {
                            "symbol": symbol,
                            "name": name,
                            "price": price_data["price"],
                            "change_24h": price_data["change_24h"],
                            "volume": price_data["volume"],
                            "market_cap": price_data["market_cap"]
                        }
                    }
        
        # General price query - show top cryptocurrencies
        top_cryptos = []
        for symbol in ["BTC", "ETH", "BNB", "ADA", "SOL"]:
            if symbol in self.price_cache:
                data = self.price_cache[symbol]
                top_cryptos.append({
                    "symbol": symbol,
                    "name": self.supported_cryptos[symbol],
                    "price": data["price"],
                    "change_24h": data["change_24h"]
                })
        
        return {
            "status": "success",
            "message": "Top cryptocurrency prices",
            "cryptocurrencies": top_cryptos
        }
    
    def _handle_portfolio_query(self, command: str) -> Dict[str, Any]:
        """Handle portfolio queries."""
        total_value = 0.0
        portfolio_data = []
        
        for symbol, holding in self.holdings.items():
            if symbol in self.price_cache:
                current_price = self.price_cache[symbol]["price"]
                current_value = holding.amount * current_price
                profit_loss = current_value - (holding.amount * holding.purchase_price)
                profit_loss_percent = (profit_loss / (holding.amount * holding.purchase_price)) * 100
                
                total_value += current_value
                
                portfolio_data.append({
                    "symbol": symbol,
                    "name": holding.name,
                    "amount": holding.amount,
                    "purchase_price": holding.purchase_price,
                    "current_price": current_price,
                    "current_value": current_value,
                    "profit_loss": profit_loss,
                    "profit_loss_percent": profit_loss_percent,
                    "purchase_date": holding.purchase_date.isoformat()
                })
        
        return {
            "status": "success",
            "message": f"Portfolio value: ${total_value:,.2f}",
            "total_value": total_value,
            "holdings": portfolio_data,
            "total_holdings": len(self.holdings)
        }
    
    def _handle_trade_command(self, command: str) -> Dict[str, Any]:
        """Handle buy/sell commands."""
        command_lower = command.lower()
        
        # Parse trade details (simplified)
        import re
        
        # Extract crypto symbol
        symbol = None
        for sym in self.supported_cryptos:
            if sym.lower() in command_lower:
                symbol = sym
                break
        
        if not symbol:
            return {
                "status": "error",
                "message": "Cryptocurrency not specified or not supported",
                "supported_cryptos": list(self.supported_cryptos.keys())
            }
        
        # Extract amount
        amount_match = re.search(r'(\d+\.?\d*)\s*(' + symbol.lower() + r')', command_lower)
        if not amount_match:
            amount_match = re.search(r'(buy|sell)\s+(\d+\.?\d*)', command_lower)
        
        if not amount_match:
            return {
                "status": "error",
                "message": "Amount not specified"
            }
        
        amount = float(amount_match.group(2))
        action = "buy" if "buy" in command_lower else "sell"
        
        if action == "buy":
            # Add to holdings
            if symbol in self.holdings:
                # Update existing holding
                current = self.holdings[symbol]
                total_amount = current.amount + amount
                avg_price = ((current.amount * current.purchase_price) + (amount * self.price_cache[symbol]["price"])) / total_amount
                current.amount = total_amount
                current.purchase_price = avg_price
            else:
                # Create new holding
                self.holdings[symbol] = CryptoHolding(
                    symbol=symbol,
                    name=self.supported_cryptos[symbol],
                    amount=amount,
                    purchase_price=self.price_cache[symbol]["price"],
                    purchase_date=datetime.now()
                )
            
            message = f"Bought {amount} {symbol} at ${self.price_cache[symbol]['price']:,.2f}"
        
        else:  # sell
            if symbol not in self.holdings or self.holdings[symbol].amount < amount:
                return {
                    "status": "error",
                    "message": f"Insufficient {symbol} holdings"
                }
            
            # Remove from holdings
            holding = self.holdings[symbol]
            holding.amount -= amount
            
            if holding.amount <= 0:
                del self.holdings[symbol]
            
            sale_value = amount * self.price_cache[symbol]["price"]
            purchase_value = amount * holding.purchase_price
            profit = sale_value - purchase_value
            
            message = f"Sold {amount} {symbol} at ${self.price_cache[symbol]['price']:,.2f}"
            if profit != 0:
                message += f" (Profit: ${profit:,.2f})"
        
        return {
            "status": "success",
            "message": message,
            "action": action,
            "symbol": symbol,
            "amount": amount,
            "price": self.price_cache[symbol]["price"]
        }
    
    def _handle_alert_command(self, command: str) -> Dict[str, Any]:
        """Handle price alert commands."""
        command_lower = command.lower()
        
        # Parse alert details
        import re
        
        # Find crypto symbol
        symbol = None
        for sym in self.supported_cryptos:
            if sym.lower() in command_lower:
                symbol = sym
                break
        
        if not symbol:
            return {
                "status": "error",
                "message": "Cryptocurrency not specified"
            }
        
        # Find price and alert type
        price_match = re.search(r'(above|below|over|under)\s+\$?(\d+\.?\d*)', command_lower)
        if not price_match:
            return {
                "status": "error",
                "message": "Alert condition not specified. Use format: 'alert when [crypto] above/below [price]'"
            }
        
        alert_type = "above" if price_match.group(1) in ["above", "over"] else "below"
        target_price = float(price_match.group(2))
        
        # Create alert
        alert_id = f"{symbol}_{alert_type}_{target_price}"
        self.price_alerts[alert_id] = PriceAlert(
            symbol=symbol,
            target_price=target_price,
            alert_type=alert_type,
            active=True,
            created_at=datetime.now()
        )
        
        # Check if condition is already met
        current_price = self.price_cache.get(symbol, {}).get("price", 0)
        condition_met = False
        
        if alert_type == "above" and current_price >= target_price:
            condition_met = True
        elif alert_type == "below" and current_price <= target_price:
            condition_met = True
        
        message = f"Price alert set: {symbol} {alert_type} ${target_price}"
        if condition_met:
            message += f" (Current price: ${current_price})"
        
        return {
            "status": "success",
            "message": message,
            "alert": {
                "symbol": symbol,
                "target_price": target_price,
                "alert_type": alert_type,
                "active": True,
                "condition_met": condition_met,
                "current_price": current_price
            }
        }
    
    def _handle_market_overview(self, command: str) -> Dict[str, Any]:
        """Handle market overview commands."""
        total_market_cap = 0
        market_data = []
        
        for symbol, name in self.supported_cryptos.items():
            if symbol in self.price_cache:
                data = self.price_cache[symbol]
                total_market_cap += data["market_cap"]
                market_data.append({
                    "symbol": symbol,
                    "name": name,
                    "price": data["price"],
                    "change_24h": data["change_24h"],
                    "market_cap": data["market_cap"]
                })
        
        # Sort by market cap
        market_data.sort(key=lambda x: x["market_cap"], reverse=True)
        
        return {
            "status": "success",
            "message": f"Cryptocurrency market overview - Total market cap: ${total_market_cap:,.0f}",
            "total_market_cap": total_market_cap,
            "market_data": market_data[:10],  # Top 10
            "cryptocurrencies_tracked": len(market_data)
        }
    
    def _handle_specific_crypto_query(self, command: str) -> Dict[str, Any]:
        """Handle queries for specific cryptocurrencies."""
        command_lower = command.lower()
        
        for symbol, name in self.supported_cryptos.items():
            if symbol.lower() in command_lower or name.lower() in command_lower:
                if symbol in self.price_cache:
                    data = self.price_cache[symbol]
                    
                    # Check if user has holdings
                    holding = self.holdings.get(symbol)
                    holding_info = None
                    if holding:
                        current_value = holding.amount * data["price"]
                        holding_info = {
                            "amount": holding.amount,
                            "purchase_price": holding.purchase_price,
                            "current_value": current_value,
                            "profit_loss": current_value - (holding.amount * holding.purchase_price)
                        }
                    
                    return {
                        "status": "success",
                        "message": f"{name} ({symbol}) detailed information",
                        "crypto": {
                            "symbol": symbol,
                            "name": name,
                            "price": data["price"],
                            "change_24h": data["change_24h"],
                            "volume": data["volume"],
                            "market_cap": data["market_cap"],
                            "holding": holding_info
                        }
                    }
        
        return {
            "status": "error",
            "message": "Cryptocurrency not found"
        }
    
    def cleanup(self) -> bool:
        """Cleanup plugin resources."""
        try:
            self.holdings.clear()
            self.price_alerts.clear()
            self.price_cache.clear()
            return super().cleanup()
        except Exception as e:
            self.logger.error(f"Error cleaning up Crypto Tracker plugin: {e}")
            return False

