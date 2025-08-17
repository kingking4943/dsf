#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gestionale Gitemania - Applicazione Desktop
Sistema completo per gestione ordini WooCommerce con sincronizzazione Supabase
Sviluppato da TechExpresso

Versione: 1.0.0
Data: 2025
"""

import sys
import os
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import traceback
from datetime import datetime, timedelta
from typing import Dict, List, Optional

# Import moduli locali
from config import config
from woocommerce_api import WooCommerceManager
from database_manager import database_manager  # SQLite per versione portable
from export_manager import ExportManager
from gui_components import (
    StatusBar, OrdersTreeView, DashboardWidget, 
    SettingsDialog, AboutDialog
)

class GestionaleGitemania:
    """Applicazione principale Gestionale Gitemania PORTABLE"""
    
    def __init__(self):
        # Componenti core
        self.root = None
        self.woo_manager = None
        self.database_manager = database_manager  # Database locale SQLite
        self.export_manager = None
        
        # GUI Components
        self.status_bar = None
        self.orders_view = None
        self.dashboard = None
        self.notebook = None
        
        # Stato applicazione
        self.current_orders = []
        self.selected_order = None
        self.sync_running = False
        
        # Inizializza applicazione
        self._init_application()
        
    def _init_application(self):
        """Inizializza applicazione e componenti"""
        try:
            print("" + "=" * 60)
            print("  GESTIONALE GITEMANIA v1.0.0")
            print("  Sviluppato da TechExpresso")
            print("  Sincronizzazione WooCommerce + Supabase")
            print("" + "=" * 60)
            
            # Inizializza managers
            self._init_managers()
            
            # Crea GUI
            self._create_gui()
            
            # Auto-connessione se configurato
            self._auto_connect()
            
            print("✅ Applicazione inizializzata correttamente")
            
        except Exception as e:
            print(f"❌ Errore inizializzazione: {e}")
            messagebox.showerror("Errore Critico", f"Errore inizializzazione applicazione:\n{e}")
            sys.exit(1)
            
    def _init_managers(self):
        """Inizializza managers componenti"""
        # WooCommerce Manager
        self.woo_manager = WooCommerceManager(on_order_update=self._on_order_update)
        
        # Database Manager locale (SQLite)
        # Già inizializzato automaticamente
        
        # Export Manager
        self.export_manager = ExportManager(
            database_manager=self.database_manager,
            on_export_complete=self._on_export_complete
        )
        
    def _create_gui(self):
        """Crea interfaccia grafica principale"""
        # Finestra principale
        self.root = tk.Tk()
        self.root.title("Gestionale Gitemania - TechExpresso")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 600)
        
        # Icona (se disponibile)
        try:
            # self.root.iconbitmap('assets/icon.ico')
            pass
        except:
            pass
            
        # Menu principale
        self._create_menu()
        
        # Toolbar
        self._create_toolbar()
        
        # Area principale con notebook
        self._create_main_area()
        
        # Status bar
        self.status_bar = StatusBar(self.root)
        self.status_bar.pack(side='bottom', fill='x')
        
        # Binding eventi finestra
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        
        # Binding eventi custom
        self._bind_custom_events()
        
    def _create_menu(self):
        """Crea menu principale"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # Menu File
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Connetti Servizi", command=self._connect_services, accelerator="Ctrl+C")
        file_menu.add_command(label="Disconnetti", command=self._disconnect_services, accelerator="Ctrl+D")
        file_menu.add_separator()
        file_menu.add_command(label="Export Ordini...", command=self._export_dialog, accelerator="Ctrl+E")
        file_menu.add_command(label="Backup Database", command=self._backup_database)
        file_menu.add_separator()
        file_menu.add_command(label="Impostazioni...", command=self._open_settings, accelerator="Ctrl+P")
        file_menu.add_separator()
        file_menu.add_command(label="Esci", command=self._on_closing, accelerator="Ctrl+Q")
        
        # Menu Ordini
        orders_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Ordini", menu=orders_menu)
        orders_menu.add_command(label="Aggiorna Lista", command=self._refresh_orders, accelerator="F5")
        orders_menu.add_command(label="Sincronizza Ora", command=self._force_sync, accelerator="Ctrl+S")
        orders_menu.add_separator()
        orders_menu.add_command(label="Filtra Ordini...", command=self._filter_orders, accelerator="Ctrl+F")
        orders_menu.add_command(label="Reset Filtri", command=self._reset_filters)
        
        # Menu Strumenti
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Strumenti", menu=tools_menu)
        tools_menu.add_command(label="Test Connessioni", command=self._test_connections)
        tools_menu.add_command(label="Cleanup Export", command=self._cleanup_exports)
        tools_menu.add_command(label="Log Applicazione", command=self._show_logs)
        
        # Menu Aiuto
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Aiuto", menu=help_menu)
        help_menu.add_command(label="Manuale Utente", command=self._show_manual)
        help_menu.add_command(label="Scorciatoie Tastiera", command=self._show_shortcuts)
        help_menu.add_separator()
        help_menu.add_command(label="Informazioni...", command=self._show_about)
        
        # Scorciatoie tastiera
        self.root.bind('<Control-c>', lambda e: self._connect_services())
        self.root.bind('<Control-d>', lambda e: self._disconnect_services())
        self.root.bind('<Control-e>', lambda e: self._export_dialog())
        self.root.bind('<Control-p>', lambda e: self._open_settings())
        self.root.bind('<Control-q>', lambda e: self._on_closing())
        self.root.bind('<F5>', lambda e: self._refresh_orders())
        self.root.bind('<Control-s>', lambda e: self._force_sync())
        self.root.bind('<Control-f>', lambda e: self._filter_orders())
        
    def _create_toolbar(self):
        """Crea toolbar principale"""
        toolbar = ttk.Frame(self.root)
        toolbar.pack(side='top', fill='x', padx=5, pady=2)
        
        # Bottoni principali
        ttk.Button(toolbar, text="🔗 Connetti", 
                  command=self._connect_services).pack(side='left', padx=2)
        ttk.Button(toolbar, text="🔄 Sincronizza", 
                  command=self._force_sync).pack(side='left', padx=2)
        ttk.Button(toolbar, text="📦 Export", 
                  command=self._export_dialog).pack(side='left', padx=2)
        
        # Separatore
        ttk.Separator(toolbar, orient='vertical').pack(side='left', fill='y', padx=10)
        
        # Info connessione
        self.connection_info = ttk.Label(toolbar, text="Disconnesso", foreground='red')
        self.connection_info.pack(side='left', padx=10)
        
        # Separatore
        ttk.Separator(toolbar, orient='vertical').pack(side='left', fill='y', padx=10)
        
        # Bottoni secondari
        ttk.Button(toolbar, text="⚙️ Impostazioni", 
                  command=self._open_settings).pack(side='right', padx=2)
        ttk.Button(toolbar, text="ℹ️ Info", 
                  command=self._show_about).pack(side='right', padx=2)
        
    def _create_main_area(self):
        """Crea area principale con notebook"""
        # Notebook per le tab
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Tab Dashboard
        self.dashboard = DashboardWidget(self.notebook)
        self.notebook.add(self.dashboard, text="📊 Dashboard")
        
        # Tab Ordini
        self.orders_view = OrdersTreeView(self.notebook, on_order_select=self._on_order_select)
        self.notebook.add(self.orders_view, text="📋 Ordini")
        
        # Tab Report (placeholder)
        report_frame = ttk.Frame(self.notebook)
        self.notebook.add(report_frame, text="📈 Report")
        
        ttk.Label(report_frame, text="Funzionalità Report in sviluppo...", 
                 font=('Arial', 12)).pack(expand=True)
        
    def _bind_custom_events(self):
        """Binding eventi personalizzati"""
        # Eventi orders view
        self.orders_view.bind('<<FiltersApplied>>', self._on_filters_applied)
        self.orders_view.bind('<<ShowOrderDetails>>', self._on_show_order_details)
        self.orders_view.bind('<<ChangeOrderStatus>>', self._on_change_order_status)
        
    def _auto_connect(self):
        """Connessione automatica se credenziali configurate + wizard primo avvio"""
        # Verifica se è il primo avvio
        if config.get('app', 'first_run', True):
            self._show_first_run_wizard()
            return
            
        woo_url = config.get('woocommerce', 'base_url')
        woo_key = config.get_encrypted('woocommerce', 'consumer_key')
        
        if woo_url and woo_key:
            # Connessione in background
            threading.Thread(target=self._connect_services, daemon=True).start()
        else:
            self.status_bar.set_status("Configurazione richiesta - Apri Impostazioni")
            
    def _show_first_run_wizard(self):
        """Mostra wizard configurazione primo avvio"""
        from tkinter import simpledialog, messagebox
        
        # Benvenuto
        result = messagebox.askquestion(
            "Benvenuto in Gestionale Gitemania PORTABLE",
            "Benvenuto! Questa è la prima volta che avvii l'applicazione.\n\n"
            "Per iniziare hai bisogno delle credenziali API del tuo negozio WooCommerce.\n\n"
            "Vuoi configurarle ora?",
            icon='question'
        )
        
        if result == 'yes':
            self._open_settings()
        
        # Segna che non è più il primo avvio
        config.set('app', 'first_run', False)
        config.save_config()
        
    def _connect_services(self):
        """Connette WooCommerce e database locale"""
        try:
            self.status_bar.set_status("Connessione in corso...")
            
            # Credenziali WooCommerce
            woo_url = config.get('woocommerce', 'base_url')
            woo_key = config.get_encrypted('woocommerce', 'consumer_key')
            woo_secret = config.get_encrypted('woocommerce', 'consumer_secret')
            
            if not all([woo_url, woo_key, woo_secret]):
                messagebox.showwarning("Configurazione Mancante", 
                                     "Configura le credenziali WooCommerce nelle Impostazioni")
                self._open_settings()
                return
                
            # Connessione WooCommerce
            woo_success = self.woo_manager.initialize(woo_url, woo_key, woo_secret)
            
            # Database locale già connesso
            db_success = self.database_manager.connected
            
            if woo_success and db_success:
                self.status_bar.set_connection_status(True, "WooCommerce + Database Locale")
                self.connection_info.configure(text="Connesso (Portable)", foreground='green')
                
                # Avvia sincronizzazione
                self._start_sync()
                
                # Carica ordini iniziali
                self._load_initial_orders()
                
                # Avvia export manager
                self.export_manager.start_scheduler()
                    
                self.status_bar.set_status("Sistema connesso e sincronizzazione attiva")
                
                # Backup automatico al primo avvio del giorno
                self._check_auto_backup()
                
            else:
                self.status_bar.set_connection_status(False, "Errore")
                self.connection_info.configure(text="Errore Connessione", foreground='red')
                self.status_bar.set_status("Errore connessione")
                
        except Exception as e:
            print(f"❌ Errore connessione servizi: {e}")
            messagebox.showerror("Errore Connessione", f"Errore connessione:\n{e}")
            self.status_bar.set_status("Errore connessione")
            
    def _check_auto_backup(self):
        """Verifica se fare backup automatico"""
        if config.get('app', 'auto_backup', True):
            last_backup = getattr(self.database_manager, 'last_backup', None)
            if not last_backup or (datetime.now() - last_backup).days >= 1:
                # Backup in background
                threading.Thread(target=self.database_manager.backup_data, daemon=True).start()
                
    def _on_order_update(self, event_data: Dict):
        """Gestisce aggiornamenti ordini da sincronizzazione"""
        try:
            order = event_data.get('order', {})
            event_type = event_data.get('event', '')
            
            # Sincronizza con database locale
            if self.database_manager and self.database_manager.connected:
                self.database_manager.sync_order(order)
                
            # Aggiorna GUI se necessario
            if event_type in ['order.created', 'order.updated']:
                self.root.after(0, self._refresh_orders)
                
        except Exception as e:
            print(f"❌ Errore gestione aggiornamento ordine: {e}")
            
    def _backup_database(self):
        """Effettua backup database locale"""
        if self.database_manager and self.database_manager.connected:
            def do_backup():
                try:
                    success = self.database_manager.backup_data()
                    if success:
                        self.root.after(0, lambda: messagebox.showinfo("Backup", "Backup locale completato con successo"))
                    else:
                        self.root.after(0, lambda: messagebox.showerror("Backup", "Errore durante il backup"))
                except Exception as e:
                    self.root.after(0, lambda: messagebox.showerror("Backup", f"Errore backup: {e}"))
                    
            threading.Thread(target=do_backup, daemon=True).start()
        else:
            messagebox.showwarning("Backup", "Database locale non disponibile")
            
    def _test_connections(self):
        """Testa connessioni"""
        results = []
        
        # Test WooCommerce
        if self.woo_manager and self.woo_manager.api:
            woo_result = self.woo_manager.test_connection()
            results.append(f"WooCommerce: {'✅' if woo_result['success'] else '❌'} {woo_result.get('message', woo_result.get('error', ''))}")
        else:
            results.append("WooCommerce: ❌ Non connesso")
            
        # Test Database Locale
        if self.database_manager and self.database_manager.connected:
            db_result = self.database_manager.test_connection()
            results.append(f"Database Locale: {'✅' if db_result['success'] else '❌'} {db_result.get('message', db_result.get('error', ''))}")
        else:
            results.append("Database Locale: ❌ Non connesso")
            
        messagebox.showinfo("Test Connessioni", "\n".join(results))
        
    def _load_initial_orders(self):
        """Carica ordini da database locale e WooCommerce"""
        def load_orders():
            try:
                # Carica da WooCommerce se connesso
                if self.woo_manager and self.woo_manager.api:
                    orders = self.woo_manager.get_orders({
                        'per_page': 50,
                        'orderby': 'date',
                        'order': 'desc'
                    })
                    
                    # Sincronizza con database locale
                    for order in orders:
                        self.database_manager.sync_order(order)
                else:
                    # Carica da database locale
                    orders = self.database_manager.get_orders({'limit': 50})
                
                # Aggiorna GUI nel thread principale
                self.root.after(0, lambda: self._update_orders_display(orders))
                
                # Carica statistiche da database locale
                stats = self.database_manager.get_order_stats(30)
                self.root.after(0, lambda: self.dashboard.update_dashboard(stats))
                
            except Exception as e:
                print(f"❌ Errore caricamento ordini: {e}")
                
        threading.Thread(target=load_orders, daemon=True).start()
            
    def _disconnect_services(self):
        """Disconnette servizi"""
        try:
            # Ferma sincronizzazione
            if self.woo_manager:
                self.woo_manager.stop_sync()
                
            # Ferma export manager
            if self.export_manager:
                self.export_manager.stop_scheduler()
                
            self.status_bar.set_connection_status(False, "")
            self.connection_info.configure(text="Disconnesso", foreground='red')
            self.status_bar.set_status("Servizi disconnessi")
            
            print("⏹️ Servizi disconnessi")
            
        except Exception as e:
            print(f"❌ Errore disconnessione: {e}")
            
    def _start_sync(self):
        """Avvia sincronizzazione"""
        if self.woo_manager and not self.sync_running:
            self.woo_manager.start_sync()
            self.sync_running = True
            self.status_bar.set_sync_status(True)
            
    def _load_initial_orders(self):
        """Carica ordini iniziali"""
        def load_orders():
            try:
                # Carica ordini recenti
                orders = self.woo_manager.get_orders({
                    'per_page': 50,
                    'orderby': 'date',
                    'order': 'desc'
                })
                
                # Aggiorna GUI nel thread principale
                self.root.after(0, lambda: self._update_orders_display(orders))
                
                # Carica statistiche
                stats = self.woo_manager.get_order_stats(30)
                self.root.after(0, lambda: self.dashboard.update_dashboard(stats))
                
            except Exception as e:
                print(f"❌ Errore caricamento ordini: {e}")
                
        threading.Thread(target=load_orders, daemon=True).start()
        
    def _update_orders_display(self, orders: List[Dict]):
        """Aggiorna visualizzazione ordini"""
        self.current_orders = orders
        self.orders_view.update_orders(orders)
        self.status_bar.set_status(f"Caricati {len(orders)} ordini")
        
    def _on_order_update(self, event_data: Dict):
        """Gestisce aggiornamenti ordini da sincronizzazione"""
        try:
            order = event_data.get('order', {})
            event_type = event_data.get('event', '')
            
            # Sincronizza con Supabase se connesso
            if self.supabase_manager and self.supabase_manager.connected:
                self.supabase_manager.sync_order(order)
                
            # Aggiorna GUI se necessario
            if event_type in ['order.created', 'order.updated']:
                self.root.after(0, self._refresh_orders)
                
        except Exception as e:
            print(f"❌ Errore gestione aggiornamento ordine: {e}")
            
    def _on_export_complete(self, export_result):
        """Gestisce completamento export"""
        if export_result.success:
            message = f"Export {export_result.export_type} completato: {export_result.total_records} ordini"
            self.status_bar.set_status(message)
        else:
            self.status_bar.set_status(f"Errore export: {export_result.error_message}")
            
    def _on_order_select(self, order: Dict):
        """Gestisce selezione ordine"""
        self.selected_order = order
        # Implementa visualizzazione dettagli se necessario
        
    def _on_filters_applied(self, event):
        """Gestisce applicazione filtri"""
        # Recupera filtri dall'evento (implementazione semplificata)
        self._refresh_orders()
        
    def _on_show_order_details(self, event):
        """Mostra dettagli ordine"""
        # Implementa dialog dettagli ordine
        pass
        
    def _on_change_order_status(self, event):
        """Cambia stato ordine"""
        # Implementa dialog cambio stato
        pass
        
    def _refresh_orders(self):
        """Aggiorna lista ordini"""
        if self.woo_manager and self.woo_manager.api:
            threading.Thread(target=self._load_initial_orders, daemon=True).start()
            
    def _force_sync(self):
        """Forza sincronizzazione immediata"""
        if self.woo_manager:
            self.status_bar.set_status("Sincronizzazione forzata in corso...")
            threading.Thread(target=self._load_initial_orders, daemon=True).start()
            
    def _export_dialog(self):
        """Apre dialog export"""
        # Implementa dialog export personalizzato
        messagebox.showinfo("Export", "Funzionalità Export Dialog in sviluppo...")
        
    def _backup_database(self):
        """Effettua backup database"""
        if self.supabase_manager and self.supabase_manager.connected:
            def do_backup():
                try:
                    success = self.supabase_manager.backup_data()
                    if success:
                        self.root.after(0, lambda: messagebox.showinfo("Backup", "Backup completato con successo"))
                    else:
                        self.root.after(0, lambda: messagebox.showerror("Backup", "Errore durante il backup"))
                except Exception as e:
                    self.root.after(0, lambda: messagebox.showerror("Backup", f"Errore backup: {e}"))
                    
            threading.Thread(target=do_backup, daemon=True).start()
        else:
            messagebox.showwarning("Backup", "Database Supabase non connesso")
            
    def _filter_orders(self):
        """Apre filtri ordini"""
        # Focus su tab ordini e filtri
        self.notebook.select(1)  # Tab ordini
        
    def _reset_filters(self):
        """Reset filtri ordini"""
        if hasattr(self.orders_view, '_reset_filters'):
            self.orders_view._reset_filters()
            
    def _test_connections(self):
        """Testa connessioni"""
        results = []
        
        # Test WooCommerce
        if self.woo_manager and self.woo_manager.api:
            woo_result = self.woo_manager.test_connection()
            results.append(f"WooCommerce: {'✅' if woo_result['success'] else '❌'} {woo_result.get('message', woo_result.get('error', ''))}")
        else:
            results.append("WooCommerce: ❌ Non connesso")
            
        # Test Supabase
        if self.supabase_manager and self.supabase_manager.connected:
            supabase_result = self.supabase_manager.test_connection()
            results.append(f"Supabase: {'✅' if supabase_result['success'] else '❌'} {supabase_result.get('message', supabase_result.get('error', ''))}")
        else:
            results.append("Supabase: ❌ Non connesso")
            
        messagebox.showinfo("Test Connessioni", "\n".join(results))
        
    def _cleanup_exports(self):
        """Pulisce file export vecchi"""
        if self.export_manager:
            removed = self.export_manager.cleanup_old_exports(30)
            messagebox.showinfo("Cleanup", f"Rimossi {removed} file export obsoleti")
        else:
            messagebox.showwarning("Cleanup", "Export manager non disponibile")
            
    def _show_logs(self):
        """Mostra log applicazione"""
        messagebox.showinfo("Log", "Funzionalità Log Viewer in sviluppo...")
        
    def _show_manual(self):
        """Mostra manuale utente"""
        messagebox.showinfo("Manuale", "Consultare il file README.md per il manuale completo")
        
    def _show_shortcuts(self):
        """Mostra scorciatoie tastiera"""
        shortcuts = (
            "Scorciatoie Tastiera:\n\n"
            "Ctrl+C - Connetti Servizi\n"
            "Ctrl+D - Disconnetti\n"
            "Ctrl+E - Export Ordini\n"
            "Ctrl+P - Impostazioni\n"
            "Ctrl+Q - Esci\n"
            "F5 - Aggiorna Ordini\n"
            "Ctrl+S - Sincronizza Ora\n"
            "Ctrl+F - Filtra Ordini"
        )
        messagebox.showinfo("Scorciatoie", shortcuts)
        
    def _show_about(self):
        """Mostra dialog about"""
        AboutDialog(self.root)
        
    def _open_settings(self):
        """Apre dialog impostazioni"""
        dialog = SettingsDialog(self.root, config.config, self._on_settings_saved)
        
    def _on_settings_saved(self, new_config: Dict):
        """Gestisce salvataggio impostazioni"""
        try:
            # Aggiorna configurazione
            for section, values in new_config.items():
                for key, value in values.items():
                    config.set(section, key, value)
                    
            config.save_config()
            
            messagebox.showinfo("Impostazioni", "Configurazione salvata con successo")
            
            # Riconnessione se necessario
            if messagebox.askyesno("Riconnessione", "Riconnettere i servizi con la nuova configurazione?"):
                self._disconnect_services()
                threading.Thread(target=self._connect_services, daemon=True).start()
                
        except Exception as e:
            messagebox.showerror("Errore", f"Errore salvataggio configurazione: {e}")
            
    def _on_closing(self):
        """Gestisce chiusura applicazione"""
        try:
            # Conferma chiusura se ci sono operazioni in corso
            if self.sync_running or (self.export_manager and self.export_manager.export_running):
                if not messagebox.askyesno("Chiusura", "Operazioni in corso. Chiudere comunque?"):
                    return
                    
            # Disconnette servizi
            self._disconnect_services()
            
            # Salva configurazione
            config.save_config()
            
            print("👋 Applicazione chiusa")
            
            # Chiude finestra
            self.root.quit()
            self.root.destroy()
            
        except Exception as e:
            print(f"❌ Errore chiusura: {e}")
            self.root.quit()
            
    def run(self):
        """Avvia applicazione"""
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            print("\n🚫 Interruzione utente")
            self._on_closing()
        except Exception as e:
            print(f"❌ Errore applicazione: {e}")
            traceback.print_exc()
            messagebox.showerror("Errore Critico", f"Errore nell'applicazione:\n{e}")

def main():
    """Funzione principale"""
    try:
        # Crea e avvia applicazione
        app = GestionaleGitemania()
        app.run()
        
    except Exception as e:
        print(f"❌ Errore fatale: {e}")
        traceback.print_exc()
        
        # Tenta di mostrare errore in GUI
        try:
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("Errore Fatale", f"Errore fatale nell'applicazione:\n{e}")
            root.destroy()
        except:
            pass
            
        sys.exit(1)

if __name__ == "__main__":
    main()
