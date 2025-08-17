#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Export Manager per Gestionale Gitemania PORTABLE
Gestisce export automatici CSV/DOCX con database locale SQLite
Sviluppato da TechExpresso
"""

import os
import csv
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import pandas as pd
from docx import Document
from docx.shared import Inches
import schedule
import threading
import time
from config import config

class ExportResult:
    """Risultato operazione export"""
    def __init__(self, success: bool, export_type: str, file_path: str = "", 
                 total_records: int = 0, error_message: str = ""):
        self.success = success
        self.export_type = export_type
        self.file_path = file_path
        self.total_records = total_records
        self.error_message = error_message

class ExportManager:
    """Gestione export automatici per versione portable"""
    
    def __init__(self, database_manager, on_export_complete=None):
        self.database_manager = database_manager
        self.on_export_complete = on_export_complete
        self.scheduler_running = False
        self.scheduler_thread = None
        self.exports_dir = config.get_exports_dir()
        
        # Crea directory export se non esiste
        if not os.path.exists(self.exports_dir):
            os.makedirs(self.exports_dir, exist_ok=True)
            
    def start_scheduler(self):
        """Avvia scheduler export automatici"""
        if self.scheduler_running:
            return
            
        self.scheduler_running = True
        
        # Configura export automatici
        export_time = config.get('app', 'export_time', '00:00')
        if config.get('export', 'auto_export', True):
            schedule.every().day.at(export_time).do(self._daily_export)
            
        # Avvia thread scheduler
        self.scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.scheduler_thread.start()
        
        print(f"📅 Scheduler export avviato - Export giornaliero alle {export_time}")
        
    def stop_scheduler(self):
        """Ferma scheduler"""
        self.scheduler_running = False
        schedule.clear()
        print("⏹️ Scheduler export fermato")
        
    def _run_scheduler(self):
        """Loop principale scheduler"""
        while self.scheduler_running:
            try:
                schedule.run_pending()
                time.sleep(60)  # Controlla ogni minuto
            except Exception as e:
                print(f"❌ Errore scheduler: {e}")
                time.sleep(300)  # Attende 5 minuti in caso di errore
                
    def _daily_export(self):
        """Export automatico giornaliero"""
        try:
            print("📊 Inizio export automatico giornaliero...")
            
            # Export CSV
            if config.get('export', 'csv_enabled', True):
                self.export_orders_csv()
                
            # Export DOCX
            if config.get('export', 'docx_enabled', True):
                self.export_orders_docx()
                
        except Exception as e:
            print(f"❌ Errore export automatico: {e}")
            
    def export_orders_csv(self, date_from: str = None, date_to: str = None) -> ExportResult:
        """Export ordini in formato CSV"""
        try:
            # Date di default (ultimi 30 giorni)
            if not date_from:
                date_from = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
            if not date_to:
                date_to = datetime.now().strftime('%Y-%m-%d')
                
            # Recupera ordini dal database
            filters = {
                'date_from': date_from,
                'date_to': date_to
            }
            orders = self.database_manager.get_orders(filters)
            
            if not orders:
                return ExportResult(False, "CSV", error_message="Nessun ordine trovato nel periodo")
                
            # Nome file
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"ordini_{date_from}_to_{date_to}_{timestamp}.csv"
            file_path = os.path.join(self.exports_dir, filename)
            
            # Prepara dati per CSV
            csv_data = []
            for order in orders:
                # Deserializza line_items se è stringa JSON
                line_items = order.get('line_items', [])
                if isinstance(line_items, str):
                    try:
                        line_items = json.loads(line_items)
                    except:
                        line_items = []
                
                # Estrae prodotti
                products = []
                for item in line_items:
                    if isinstance(item, dict):
                        product_name = item.get('name', 'N/A')
                        quantity = item.get('quantity', 0)
                        products.append(f"{product_name} (x{quantity})")
                
                csv_data.append({
                    'ID Ordine': order.get('woo_id', ''),
                    'Numero Ordine': order.get('order_number', ''),
                    'Data': order.get('date_created', ''),
                    'Cliente': order.get('customer_name', ''),
                    'Email': order.get('customer_email', ''),
                    'Stato': order.get('status', ''),
                    'Totale': order.get('total', 0),
                    'Valuta': order.get('currency', 'EUR'),
                    'Metodo Pagamento': order.get('payment_method_title', ''),
                    'Prodotti': '; '.join(products),
                    'Spedizione': order.get('shipping_total', 0)
                })
            
            # Crea CSV
            with open(file_path, 'w', newline='', encoding='utf-8-sig') as csvfile:
                fieldnames = csv_data[0].keys() if csv_data else []
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(csv_data)
                
            # Log export
            self._log_export('CSV', filename, file_path, len(orders), date_from, date_to)
            
            result = ExportResult(True, "CSV", file_path, len(orders))
            
            if self.on_export_complete:
                self.on_export_complete(result)
                
            print(f"✅ Export CSV completato: {filename} ({len(orders)} ordini)")
            return result
            
        except Exception as e:
            error_msg = f"Errore export CSV: {e}"
            print(f"❌ {error_msg}")
            result = ExportResult(False, "CSV", error_message=error_msg)
            
            if self.on_export_complete:
                self.on_export_complete(result)
                
            return result
            
    def export_orders_docx(self, date_from: str = None, date_to: str = None) -> ExportResult:
        """Export ordini in formato DOCX"""
        try:
            # Date di default (ultimi 30 giorni)
            if not date_from:
                date_from = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
            if not date_to:
                date_to = datetime.now().strftime('%Y-%m-%d')
                
            # Recupera ordini dal database
            filters = {
                'date_from': date_from,
                'date_to': date_to
            }
            orders = self.database_manager.get_orders(filters)
            
            if not orders:
                return ExportResult(False, "DOCX", error_message="Nessun ordine trovato nel periodo")
                
            # Nome file
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"report_ordini_{date_from}_to_{date_to}_{timestamp}.docx"
            file_path = os.path.join(self.exports_dir, filename)
            
            # Crea documento
            doc = Document()
            
            # Intestazione
            title = doc.add_heading('Report Ordini Gitemania', 0)
            title.alignment = 1  # Centra
            
            # Info report
            doc.add_paragraph(f'Periodo: {date_from} - {date_to}')
            doc.add_paragraph(f'Totale ordini: {len(orders)}')
            doc.add_paragraph(f'Generato il: {datetime.now().strftime("%d/%m/%Y %H:%M")}')
            doc.add_paragraph('')
            
            # Statistiche rapide
            total_revenue = sum(float(order.get('total', 0)) for order in orders)
            avg_order = total_revenue / len(orders) if orders else 0
            
            stats_para = doc.add_paragraph('Statistiche Periodo:')
            stats_para.style = 'Heading 2'
            doc.add_paragraph(f'• Fatturato totale: €{total_revenue:.2f}')
            doc.add_paragraph(f'• Valore medio ordine: €{avg_order:.2f}')
            doc.add_paragraph('')
            
            # Tabella ordini
            table_para = doc.add_paragraph('Dettaglio Ordini:')
            table_para.style = 'Heading 2'
            
            # Crea tabella
            table = doc.add_table(rows=1, cols=6)
            table.style = 'Table Grid'
            
            # Intestazioni tabella
            hdr_cells = table.rows[0].cells
            hdr_cells[0].text = 'Numero'
            hdr_cells[1].text = 'Data'
            hdr_cells[2].text = 'Cliente'
            hdr_cells[3].text = 'Stato'
            hdr_cells[4].text = 'Totale'
            hdr_cells[5].text = 'Pagamento'
            
            # Righe dati
            for order in orders[:50]:  # Limita a 50 ordini per performance
                row_cells = table.add_row().cells
                row_cells[0].text = str(order.get('order_number', ''))
                row_cells[1].text = order.get('date_created', '')[:10] if order.get('date_created') else ''
                row_cells[2].text = order.get('customer_name', '')
                row_cells[3].text = order.get('status', '')
                row_cells[4].text = f"€{order.get('total', 0)}"
                row_cells[5].text = order.get('payment_method_title', '')
                
            # Salva documento
            doc.save(file_path)
            
            # Log export
            self._log_export('DOCX', filename, file_path, len(orders), date_from, date_to)
            
            result = ExportResult(True, "DOCX", file_path, len(orders))
            
            if self.on_export_complete:
                self.on_export_complete(result)
                
            print(f"✅ Export DOCX completato: {filename} ({len(orders)} ordini)")
            return result
            
        except Exception as e:
            error_msg = f"Errore export DOCX: {e}"
            print(f"❌ {error_msg}")
            result = ExportResult(False, "DOCX", error_message=error_msg)
            
            if self.on_export_complete:
                self.on_export_complete(result)
                
            return result
            
    def _log_export(self, export_type: str, filename: str, file_path: str, 
                   total_records: int, date_from: str, date_to: str):
        """Log operazione export nel database"""
        try:
            import sqlite3
            
            with sqlite3.connect(self.database_manager.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO export_logs (
                        export_type, file_name, file_path, total_records,
                        date_from, date_to, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (export_type, filename, file_path, total_records, 
                      date_from, date_to, 'completed'))
                conn.commit()
                
        except Exception as e:
            print(f"⚠️ Errore log export: {e}")
            
    def cleanup_old_exports(self, days: int = 30) -> int:
        """Rimuove file export vecchi"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            removed_count = 0
            
            for filename in os.listdir(self.exports_dir):
                file_path = os.path.join(self.exports_dir, filename)
                
                if os.path.isfile(file_path):
                    file_date = datetime.fromtimestamp(os.path.getctime(file_path))
                    
                    if file_date < cutoff_date:
                        try:
                            os.remove(file_path)
                            removed_count += 1
                            print(f"🗑️ Rimosso: {filename}")
                        except Exception as e:
                            print(f"⚠️ Errore rimozione {filename}: {e}")
                            
            return removed_count
            
        except Exception as e:
            print(f"❌ Errore cleanup export: {e}")
            return 0
            
    def get_export_stats(self) -> Dict:
        """Statistiche export"""
        try:
            import sqlite3
            
            with sqlite3.connect(self.database_manager.db_path) as conn:
                cursor = conn.cursor()
                
                # Conta export per tipo
                cursor.execute('''
                    SELECT export_type, COUNT(*), SUM(total_records)
                    FROM export_logs 
                    WHERE created_at >= date('now', '-30 days')
                    GROUP BY export_type
                ''')
                
                stats = {}
                for row in cursor.fetchall():
                    export_type, count, total_records = row
                    stats[export_type] = {
                        'count': count,
                        'total_records': total_records or 0
                    }
                    
                return stats
                
        except Exception as e:
            print(f"❌ Errore statistiche export: {e}")
            return {}
