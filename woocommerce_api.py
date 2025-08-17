#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Modulo WooCommerce API per Gestionale Gitemania
Implementa sincronizzazione ordini con polling e webhook
Sviluppato da TechExpresso
"""

import requests
import threading
import time
import hmac
import hashlib
import base64
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable
from woocommerce import API
from flask import Flask, request, jsonify
from waitress import serve
import json
from config import config

class WooCommerceManager:
    """Gestione API WooCommerce con sincronizzazione real-time"""
    
    def __init__(self, on_order_update: Callable = None):
        self.api = None
        self.webhook_app = None
        self.webhook_thread = None
        self.polling_thread = None
        self.sync_running = False
        self.last_sync = datetime.now()
        self.on_order_update = on_order_update or self._default_order_handler
        self.orders_cache = {}
        
    def initialize(self, base_url: str, consumer_key: str, consumer_secret: str) -> bool:
        """Inizializza connessione API WooCommerce"""
        try:
            self.api = API(
                url=base_url,
                consumer_key=consumer_key,
                consumer_secret=consumer_secret,
                version="wc/v3",
                timeout=30,
                verify_ssl=True
            )
            
            # Test connessione
            response = self.api.get("orders", params={"per_page": 1})
            if response.status_code == 200:
                print(f"✅ Connessione WooCommerce stabilita: {base_url}")
                return True
            else:
                print(f"❌ Errore connessione WooCommerce: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Errore inizializzazione WooCommerce: {e}")
            return False
            
    def start_sync(self):
        """Avvia sincronizzazione ibrida polling + webhook"""
        if self.sync_running:
            return
            
        self.sync_running = True
        
        # Avvia webhook server
        if config.get('app', 'polling_enabled', True):
            self._start_webhook_server()
            
        # Avvia polling di backup
        self._start_polling()
        
        print("🔄 Sincronizzazione WooCommerce avviata")
        
    def stop_sync(self):
        """Ferma sincronizzazione"""
        self.sync_running = False
        print("⏹️ Sincronizzazione WooCommerce fermata")
        
    def _start_webhook_server(self):
        """Avvia server webhook locale"""
        if self.webhook_app is not None:
            return
            
        self.webhook_app = Flask(__name__)
        
        @self.webhook_app.route('/woocommerce-webhook', methods=['POST'])
        def handle_webhook():
            try:
                # Verifica signature se configurata
                webhook_secret = config.get('woocommerce', 'webhook_secret', '')
                if webhook_secret:
                    signature = request.headers.get('X-WC-Webhook-Signature', '')
                    if not self._verify_webhook_signature(request.data, signature, webhook_secret):
                        return 'Unauthorized', 401
                
                # Elabora evento
                data = request.json
                event_type = request.headers.get('X-WC-Webhook-Topic', 'unknown')
                
                print(f"📥 Webhook ricevuto: {event_type}")
                
                if event_type.startswith('order.'):
                    self._handle_order_webhook(event_type, data)
                    
                return 'OK', 200
                
            except Exception as e:
                print(f"❌ Errore webhook: {e}")
                return 'Error', 500
                
        # Avvia server in thread separato
        def run_webhook():
            port = config.get('app', 'webhook_port', 5000)
            serve(self.webhook_app, host='127.0.0.1', port=port, threads=4)
            
        self.webhook_thread = threading.Thread(target=run_webhook, daemon=True)
        self.webhook_thread.start()
        
        port = config.get('app', 'webhook_port', 5000)
        print(f"🌐 Webhook server avviato su http://127.0.0.1:{port}/woocommerce-webhook")
        
    def _start_polling(self):
        """Avvia polling di backup"""
        def polling_loop():
            while self.sync_running:
                try:
                    self._sync_orders()
                    interval = config.get('app', 'sync_interval', 30)
                    time.sleep(interval)
                except Exception as e:
                    print(f"❌ Errore polling: {e}")
                    time.sleep(60)  # Attende 1 minuto in caso di errore
                    
        self.polling_thread = threading.Thread(target=polling_loop, daemon=True)
        self.polling_thread.start()
        
    def _verify_webhook_signature(self, payload: bytes, signature: str, secret: str) -> bool:
        """Verifica signature webhook HMAC SHA256"""
        try:
            expected = base64.b64encode(
                hmac.new(
                    secret.encode(),
                    payload,
                    hashlib.sha256
                ).digest()
            ).decode()
            return hmac.compare_digest(expected, signature)
        except:
            return False
            
    def _handle_order_webhook(self, event_type: str, order_data: dict):
        """Gestisce webhook ordini"""
        try:
            order_id = order_data.get('id')
            if not order_id:
                return
                
            # Aggiorna cache
            self.orders_cache[order_id] = order_data
            
            # Notifica handler
            self.on_order_update({
                'type': 'webhook',
                'event': event_type,
                'order': order_data,
                'timestamp': datetime.now()
            })
            
        except Exception as e:
            print(f"❌ Errore gestione webhook ordine: {e}")
            
    def _sync_orders(self):
        """Sincronizzazione ordini via polling"""
        if not self.api:
            return
            
        try:
            # Parametri query
            params = {
                'modified_after': (self.last_sync - timedelta(minutes=5)).isoformat(),
                'per_page': config.get('app', 'per_page', 50),
                'orderby': 'date',
                'order': 'desc'
            }
            
            response = self.api.get('orders', params=params)
            
            if response.status_code == 200:
                orders = response.json()
                
                if orders:
                    print(f"📦 Sincronizzati {len(orders)} ordini")
                    
                    for order in orders:
                        order_id = order.get('id')
                        
                        # Controlla se è un aggiornamento
                        if order_id not in self.orders_cache or self.orders_cache[order_id] != order:
                            self.orders_cache[order_id] = order
                            
                            # Notifica handler
                            self.on_order_update({
                                'type': 'polling',
                                'event': 'order.sync',
                                'order': order,
                                'timestamp': datetime.now()
                            })
                            
                self.last_sync = datetime.now()
                
            else:
                print(f"⚠️ Errore sincronizzazione: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Errore sincronizzazione ordini: {e}")
            
    def get_orders(self, params: dict = None) -> List[dict]:
        """Recupera lista ordini"""
        if not self.api:
            return []
            
        try:
            default_params = {
                'per_page': config.get('app', 'per_page', 50),
                'orderby': 'date',
                'order': 'desc'
            }
            
            if params:
                default_params.update(params)
                
            response = self.api.get('orders', params=default_params)
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"❌ Errore recupero ordini: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ Errore get_orders: {e}")
            return []
            
    def get_order(self, order_id: int) -> Optional[dict]:
        """Recupera singolo ordine"""
        if not self.api:
            return None
            
        try:
            response = self.api.get(f'orders/{order_id}')
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"❌ Errore recupero ordine {order_id}: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ Errore get_order: {e}")
            return None
            
    def update_order_status(self, order_id: int, status: str) -> bool:
        """Aggiorna stato ordine"""
        if not self.api:
            return False
            
        try:
            data = {'status': status}
            response = self.api.put(f'orders/{order_id}', data)
            
            if response.status_code == 200:
                print(f"✅ Stato ordine {order_id} aggiornato a: {status}")
                return True
            else:
                print(f"❌ Errore aggiornamento ordine {order_id}: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Errore update_order_status: {e}")
            return False
            
    def get_order_stats(self, days: int = 30) -> dict:
        """Recupera statistiche ordini"""
        if not self.api:
            return {}
            
        try:
            # Data limite
            date_from = (datetime.now() - timedelta(days=days)).isoformat()
            
            params = {
                'after': date_from,
                'per_page': 100
            }
            
            response = self.api.get('orders', params=params)
            
            if response.status_code == 200:
                orders = response.json()
                
                stats = {
                    'total_orders': len(orders),
                    'total_revenue': sum(float(order.get('total', 0)) for order in orders),
                    'by_status': {},
                    'by_date': {},
                    'period_days': days
                }
                
                # Conteggi per stato
                for order in orders:
                    status = order.get('status', 'unknown')
                    stats['by_status'][status] = stats['by_status'].get(status, 0) + 1
                    
                    # Conteggi per data
                    date_created = order.get('date_created', '')[:10]  # YYYY-MM-DD
                    stats['by_date'][date_created] = stats['by_date'].get(date_created, 0) + 1
                    
                return stats
            else:
                print(f"❌ Errore recupero statistiche: {response.status_code}")
                return {}
                
        except Exception as e:
            print(f"❌ Errore get_order_stats: {e}")
            return {}
            
    def _default_order_handler(self, event_data: dict):
        """Handler default per eventi ordini"""
        event_type = event_data.get('event', 'unknown')
        order = event_data.get('order', {})
        order_id = order.get('id', 'N/A')
        
        print(f"📝 Evento ordine: {event_type} - ID: {order_id}")
        
    def test_connection(self) -> dict:
        """Testa connessione API"""
        if not self.api:
            return {'success': False, 'error': 'API non inizializzata'}
            
        try:
            # Test con richiesta semplice
            response = self.api.get('orders', params={'per_page': 1})
            
            result = {
                'success': response.status_code == 200,
                'status_code': response.status_code,
                'response_time': None,
                'api_version': 'wc/v3'
            }
            
            if result['success']:
                data = response.json()
                result['total_orders'] = response.headers.get('X-WC-Total', 'N/A')
                result['message'] = 'Connessione riuscita'
            else:
                result['error'] = f"HTTP {response.status_code}"
                
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
