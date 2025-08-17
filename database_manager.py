#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Database Manager SQLite per Gestionale Gitemania PORTABLE
Gestisce database locale e sincronizzazione dati
Sviluppato da TechExpresso
"""

import sqlite3
import json
import hashlib
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import threading
from config import config

class DatabaseManager:
    """Gestione database SQLite locale per versione portable"""
    
    def __init__(self):
        self.db_path = config.get_database_path()
        self.connected = False
        self.last_backup = None
        self.lock = threading.Lock()
        self._initialize_database()
        
    def _initialize_database(self) -> bool:
        """Inizializza database SQLite"""
        try:
            # Verifica se il database esiste già
            if not os.path.exists(self.db_path):
                print(f"🗄️ Creazione nuovo database: {self.db_path}")
                
            # Connessione al database
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                # Crea tabelle
                self._create_tables(cursor)
                conn.commit()
                
                self.connected = True
                print(f"✅ Database SQLite inizializzato: {self.db_path}")
                return True
                
        except Exception as e:
            print(f"❌ Errore inizializzazione database: {e}")
            return False
            
    def _create_tables(self, cursor):
        """Crea tabelle necessarie"""
        
        # Tabella ordini
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                woo_id INTEGER UNIQUE NOT NULL,
                order_number TEXT,
                status TEXT,
                currency TEXT DEFAULT 'EUR',
                total REAL,
                total_tax REAL,
                shipping_total REAL,
                customer_id INTEGER,
                customer_email TEXT,
                customer_name TEXT,
                billing_data TEXT,
                shipping_data TEXT,
                line_items TEXT,
                shipping_lines TEXT,
                payment_method TEXT,
                payment_method_title TEXT,
                date_created TEXT,
                date_modified TEXT,
                date_completed TEXT,
                raw_data TEXT,
                hash_signature TEXT,
                sync_status TEXT DEFAULT 'synced',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabella clienti
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                woo_id INTEGER UNIQUE,
                email TEXT UNIQUE,
                first_name TEXT,
                last_name TEXT,
                phone TEXT,
                total_orders INTEGER DEFAULT 0,
                total_spent REAL DEFAULT 0,
                last_order_date TEXT,
                billing_data TEXT,
                shipping_data TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabella prodotti
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                woo_id INTEGER UNIQUE,
                sku TEXT,
                name TEXT,
                price REAL,
                regular_price REAL,
                sale_price REAL,
                stock_quantity INTEGER,
                manage_stock BOOLEAN DEFAULT 0,
                in_stock BOOLEAN DEFAULT 1,
                categories TEXT,
                images TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabella log export
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS export_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                export_type TEXT,
                file_name TEXT,
                file_path TEXT,
                total_records INTEGER,
                date_from TEXT,
                date_to TEXT,
                status TEXT,
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabella configurazione app
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS app_config (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Indici per performance
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_orders_woo_id ON orders(woo_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(date_created)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_customers_email ON customers(email)')
        
        print("📋 Tabelle database create/verificate")
        
    def sync_order(self, order_data: dict) -> bool:
        """Sincronizza ordine con database locale"""
        if not self.connected:
            return False
            
        with self.lock:
            try:
                # Calcola hash per rilevare modifiche
                order_hash = self._calculate_order_hash(order_data)
                
                # Estrae dati principali
                order_record = self._extract_order_data(order_data, order_hash)
                
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    
                    # Verifica se esiste già
                    cursor.execute(
                        'SELECT id, hash_signature FROM orders WHERE woo_id = ?',
                        (order_data['id'],)
                    )
                    existing = cursor.fetchone()
                    
                    if existing:
                        # Aggiorna se hash diverso
                        if existing[1] != order_hash:
                            cursor.execute('''
                                UPDATE orders SET
                                    order_number = ?, status = ?, currency = ?, total = ?,
                                    total_tax = ?, shipping_total = ?, customer_id = ?,
                                    customer_email = ?, customer_name = ?, billing_data = ?,
                                    shipping_data = ?, line_items = ?, shipping_lines = ?,
                                    payment_method = ?, payment_method_title = ?,
                                    date_created = ?, date_modified = ?, date_completed = ?,
                                    raw_data = ?, hash_signature = ?, updated_at = CURRENT_TIMESTAMP
                                WHERE woo_id = ?
                            ''', (*order_record.values(), order_data['id']))
                            print(f"🔄 Ordine {order_data['id']} aggiornato")
                    else:
                        # Inserisce nuovo ordine
                        cursor.execute('''
                            INSERT INTO orders (
                                woo_id, order_number, status, currency, total, total_tax,
                                shipping_total, customer_id, customer_email, customer_name,
                                billing_data, shipping_data, line_items, shipping_lines,
                                payment_method, payment_method_title, date_created,
                                date_modified, date_completed, raw_data, hash_signature
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ''', tuple(order_record.values()))
                        print(f"➕ Ordine {order_data['id']} inserito")
                        
                    conn.commit()
                    
                # Sincronizza cliente se presente
                if order_data.get('customer_id'):
                    self._sync_customer_from_order(order_data)
                    
                return True
                
            except Exception as e:
                print(f"❌ Errore sincronizzazione ordine {order_data.get('id', 'N/A')}: {e}")
                return False
                
    def _calculate_order_hash(self, order_data: dict) -> str:
        """Calcola hash MD5 dell'ordine per rilevare modifiche"""
        significant_fields = [
            'status', 'total', 'date_modified', 'line_items',
            'shipping_lines', 'payment_method'
        ]
        
        hash_data = {}
        for field in significant_fields:
            if field in order_data:
                hash_data[field] = order_data[field]
                
        hash_string = json.dumps(hash_data, sort_keys=True, default=str)
        return hashlib.md5(hash_string.encode()).hexdigest()
        
    def _extract_order_data(self, order_data: dict, order_hash: str) -> dict:
        """Estrae dati ordine per database"""
        billing = order_data.get('billing', {})
        shipping = order_data.get('shipping', {})
        
        return {
            'woo_id': order_data['id'],
            'order_number': order_data.get('number', ''),
            'status': order_data.get('status', ''),
            'currency': order_data.get('currency', 'EUR'),
            'total': float(order_data.get('total', 0)),
            'total_tax': float(order_data.get('total_tax', 0)),
            'shipping_total': float(order_data.get('shipping_total', 0)),
            'customer_id': order_data.get('customer_id'),
            'customer_email': billing.get('email', ''),
            'customer_name': f"{billing.get('first_name', '')} {billing.get('last_name', '')}".strip(),
            'billing_data': json.dumps(billing),
            'shipping_data': json.dumps(shipping),
            'line_items': json.dumps(order_data.get('line_items', [])),
            'shipping_lines': json.dumps(order_data.get('shipping_lines', [])),
            'payment_method': order_data.get('payment_method', ''),
            'payment_method_title': order_data.get('payment_method_title', ''),
            'date_created': order_data.get('date_created'),
            'date_modified': order_data.get('date_modified'),
            'date_completed': order_data.get('date_completed'),
            'raw_data': json.dumps(order_data),
            'hash_signature': order_hash
        }
        
    def _sync_customer_from_order(self, order_data: dict):
        """Sincronizza dati cliente dall'ordine"""
        try:
            billing = order_data.get('billing', {})
            customer_id = order_data.get('customer_id')
            
            if not customer_id or not billing.get('email'):
                return
                
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Verifica se cliente esiste
                cursor.execute('SELECT id FROM customers WHERE woo_id = ?', (customer_id,))
                existing = cursor.fetchone()
                
                customer_data = (
                    customer_id,
                    billing.get('email'),
                    billing.get('first_name', ''),
                    billing.get('last_name', ''),
                    billing.get('phone', ''),
                    json.dumps(billing),
                    json.dumps(order_data.get('shipping', {}))
                )
                
                if existing:
                    cursor.execute('''
                        UPDATE customers SET
                            email = ?, first_name = ?, last_name = ?, phone = ?,
                            billing_data = ?, shipping_data = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE woo_id = ?
                    ''', customer_data[1:] + (customer_id,))
                else:
                    cursor.execute('''
                        INSERT INTO customers (woo_id, email, first_name, last_name, phone, billing_data, shipping_data)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', customer_data)
                    
                conn.commit()
                
        except Exception as e:
            print(f"❌ Errore sincronizzazione cliente: {e}")
            
    def get_orders(self, filters: dict = None) -> List[dict]:
        """Recupera ordini dal database locale"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                # Query base
                query = "SELECT * FROM orders"
                params = []
                
                # Applica filtri se specificati
                if filters:
                    conditions = []
                    
                    if filters.get('status'):
                        conditions.append("status = ?")
                        params.append(filters['status'])
                        
                    if filters.get('date_from'):
                        conditions.append("date_created >= ?")
                        params.append(filters['date_from'])
                        
                    if filters.get('date_to'):
                        conditions.append("date_created <= ?")
                        params.append(filters['date_to'])
                        
                    if conditions:
                        query += " WHERE " + " AND ".join(conditions)
                        
                query += " ORDER BY date_created DESC"
                
                if filters and filters.get('limit'):
                    query += f" LIMIT {filters['limit']}"
                    
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                # Converte in lista di dizionari
                orders = []
                for row in rows:
                    order = dict(row)
                    # Deserializza JSON fields
                    for field in ['billing_data', 'shipping_data', 'line_items', 'shipping_lines', 'raw_data']:
                        if order[field]:
                            try:
                                order[field] = json.loads(order[field])
                            except:
                                order[field] = {}
                    orders.append(order)
                    
                return orders
                
        except Exception as e:
            print(f"❌ Errore recupero ordini: {e}")
            return []
            
    def get_order_stats(self, days: int = 30) -> dict:
        """Calcola statistiche ordini"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                date_from = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
                
                # Totale ordini
                cursor.execute(
                    "SELECT COUNT(*) FROM orders WHERE date_created >= ?",
                    (date_from,)
                )
                total_orders = cursor.fetchone()[0]
                
                # Fatturato totale
                cursor.execute(
                    "SELECT SUM(total) FROM orders WHERE date_created >= ? AND status NOT IN ('cancelled', 'failed')",
                    (date_from,)
                )
                total_revenue = cursor.fetchone()[0] or 0
                
                # Ordini per stato
                cursor.execute(
                    "SELECT status, COUNT(*) FROM orders WHERE date_created >= ? GROUP BY status",
                    (date_from,)
                )
                status_stats = dict(cursor.fetchall())
                
                return {
                    'total_orders': total_orders,
                    'total_revenue': float(total_revenue),
                    'status_breakdown': status_stats,
                    'period_days': days
                }
                
        except Exception as e:
            print(f"❌ Errore calcolo statistiche: {e}")
            return {'total_orders': 0, 'total_revenue': 0, 'status_breakdown': {}}
            
    def backup_data(self, backup_path: str = None) -> bool:
        """Effettua backup del database"""
        try:
            if not backup_path:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                backup_path = os.path.join(config.get_logs_dir(), f'backup_{timestamp}.db')
                
            # Copia il file database
            import shutil
            shutil.copy2(self.db_path, backup_path)
            
            print(f"💾 Backup creato: {backup_path}")
            self.last_backup = datetime.now()
            return True
            
        except Exception as e:
            print(f"❌ Errore backup: {e}")
            return False
            
    def test_connection(self) -> dict:
        """Testa connessione database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM orders")
                count = cursor.fetchone()[0]
                
                return {
                    'success': True,
                    'message': f"Database connesso ({count} ordini)"
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
            
    def cleanup_old_data(self, days: int = 90) -> int:
        """Rimuove dati vecchi per mantenere database efficiente"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cutoff_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
                
                # Rimuove solo ordini completati/cancellati molto vecchi
                cursor.execute('''
                    DELETE FROM orders 
                    WHERE date_created < ? 
                    AND status IN ('completed', 'cancelled', 'refunded')
                ''', (cutoff_date,))
                
                deleted_count = cursor.rowcount
                conn.commit()
                
                print(f"🧹 Rimossi {deleted_count} ordini obsoleti")
                return deleted_count
                
        except Exception as e:
            print(f"❌ Errore cleanup: {e}")
            return 0

# Istanza globale per la versione portable
database_manager = DatabaseManager()