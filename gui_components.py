#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Componenti GUI per Gestionale Gitemania
Interfaccia desktop con tkinter
Sviluppato da TechExpresso
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinter.scrolledtext import ScrolledText
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Callable, Optional
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import pandas as pd
from config import config

class StatusBar(ttk.Frame):
    """Barra di stato applicazione"""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.status_var = tk.StringVar(value="Pronto")
        self.connection_var = tk.StringVar(value="Disconnesso")
        
        # Label stato principale
        self.status_label = ttk.Label(self, textvariable=self.status_var)
        self.status_label.pack(side=tk.LEFT, padx=(5, 20))
        
        # Separatore
        ttk.Separator(self, orient='vertical').pack(side=tk.LEFT, fill='y', padx=5)
        
        # Stato connessione
        self.conn_label = ttk.Label(self, textvariable=self.connection_var)
        self.conn_label.pack(side=tk.LEFT, padx=5)
        
        # Indicatore sync
        self.sync_indicator = ttk.Label(self, text="⏸️", font=('Arial', 12))
        self.sync_indicator.pack(side=tk.RIGHT, padx=5)
        
        # TechExpresso branding
        self.brand_label = ttk.Label(self, text="Powered by TechExpresso", 
                                   font=('Arial', 8), foreground='gray')
        self.brand_label.pack(side=tk.RIGHT, padx=(20, 5))
        
    def set_status(self, message: str):
        """Aggiorna messaggio stato"""
        self.status_var.set(message)
        
    def set_connection_status(self, connected: bool, service: str = ""):
        """Aggiorna stato connessione"""
        if connected:
            self.connection_var.set(f"✅ {service} Connesso")
            self.conn_label.configure(foreground='green')
        else:
            self.connection_var.set(f"❌ {service} Disconnesso")
            self.conn_label.configure(foreground='red')
            
    def set_sync_status(self, syncing: bool):
        """Aggiorna indicatore sincronizzazione"""
        if syncing:
            self.sync_indicator.configure(text="🔄", foreground='blue')
        else:
            self.sync_indicator.configure(text="⏸️", foreground='gray')

class OrdersTreeView(ttk.Frame):
    """Widget per visualizzazione lista ordini"""
    
    def __init__(self, parent, on_order_select: Callable = None):
        super().__init__(parent)
        self.on_order_select = on_order_select
        self.orders_data = []
        
        self._create_widgets()
        
    def _create_widgets(self):
        """Crea componenti interfaccia"""
        # Frame filtri
        filters_frame = ttk.LabelFrame(self, text="Filtri Ricerca", padding=10)
        filters_frame.pack(fill='x', padx=5, pady=5)
        
        # Filtro stato
        ttk.Label(filters_frame, text="Stato:").grid(row=0, column=0, sticky='w', padx=(0, 5))
        self.status_var = tk.StringVar()
        status_combo = ttk.Combobox(filters_frame, textvariable=self.status_var, width=15)
        status_combo['values'] = ('Tutti', 'pending', 'processing', 'on-hold', 'completed', 'cancelled', 'refunded', 'failed')
        status_combo.set('Tutti')
        status_combo.grid(row=0, column=1, sticky='w', padx=(0, 15))
        
        # Filtro data
        ttk.Label(filters_frame, text="Data da:").grid(row=0, column=2, sticky='w', padx=(0, 5))
        self.date_from_var = tk.StringVar(value=(datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d'))
        date_from_entry = ttk.Entry(filters_frame, textvariable=self.date_from_var, width=12)
        date_from_entry.grid(row=0, column=3, sticky='w', padx=(0, 10))
        
        ttk.Label(filters_frame, text="a:").grid(row=0, column=4, sticky='w', padx=(0, 5))
        self.date_to_var = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
        date_to_entry = ttk.Entry(filters_frame, textvariable=self.date_to_var, width=12)
        date_to_entry.grid(row=0, column=5, sticky='w', padx=(0, 15))
        
        # Filtro cliente
        ttk.Label(filters_frame, text="Cliente:").grid(row=0, column=6, sticky='w', padx=(0, 5))
        self.customer_var = tk.StringVar()
        customer_entry = ttk.Entry(filters_frame, textvariable=self.customer_var, width=20)
        customer_entry.grid(row=0, column=7, sticky='w', padx=(0, 15))
        
        # Bottone applica filtri
        ttk.Button(filters_frame, text="Applica Filtri", 
                  command=self._apply_filters).grid(row=0, column=8, padx=10)
        
        # Bottone reset
        ttk.Button(filters_frame, text="Reset", 
                  command=self._reset_filters).grid(row=0, column=9, padx=(0, 10))
        
        # Frame treeview
        tree_frame = ttk.Frame(self)
        tree_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Treeview con scrollbar
        columns = ('ID', 'Cliente', 'Stato', 'Totale', 'Data', 'Pagamento')
        self.tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=15)
        
        # Configurazione colonne
        self.tree.heading('ID', text='ID Ordine')
        self.tree.heading('Cliente', text='Cliente')
        self.tree.heading('Stato', text='Stato')
        self.tree.heading('Totale', text='Totale')
        self.tree.heading('Data', text='Data Creazione')
        self.tree.heading('Pagamento', text='Metodo Pagamento')
        
        self.tree.column('ID', width=80, anchor='center')
        self.tree.column('Cliente', width=200)
        self.tree.column('Stato', width=100, anchor='center')
        self.tree.column('Totale', width=80, anchor='e')
        self.tree.column('Data', width=140, anchor='center')
        self.tree.column('Pagamento', width=150)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=self.tree.yview)
        h_scrollbar = ttk.Scrollbar(tree_frame, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack treeview e scrollbars
        self.tree.grid(row=0, column=0, sticky='nsew')
        v_scrollbar.grid(row=0, column=1, sticky='ns')
        h_scrollbar.grid(row=1, column=0, sticky='ew')
        
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
        
        # Binding eventi
        self.tree.bind('<<TreeviewSelect>>', self._on_tree_select)
        
        # Menu contestuale
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Visualizza Dettagli", command=self._show_order_details)
        self.context_menu.add_command(label="Cambia Stato", command=self._change_order_status)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Copia ID Ordine", command=self._copy_order_id)
        
        self.tree.bind('<Button-3>', self._show_context_menu)
        
    def _apply_filters(self):
        """Applica filtri alla lista ordini"""
        filters = {
            'status': self.status_var.get() if self.status_var.get() != 'Tutti' else None,
            'date_from': f"{self.date_from_var.get()}T00:00:00" if self.date_from_var.get() else None,
            'date_to': f"{self.date_to_var.get()}T23:59:59" if self.date_to_var.get() else None,
            'customer_email': self.customer_var.get() if self.customer_var.get() else None
        }
        
        # Rimuove filtri vuoti
        filters = {k: v for k, v in filters.items() if v is not None}
        
        # Evento per applicazione filtri
        self.event_generate('<<FiltersApplied>>', data=filters)
        
    def _reset_filters(self):
        """Reset filtri"""
        self.status_var.set('Tutti')
        self.date_from_var.set((datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d'))
        self.date_to_var.set(datetime.now().strftime('%Y-%m-%d'))
        self.customer_var.set('')
        self._apply_filters()
        
    def update_orders(self, orders: List[Dict]):
        """Aggiorna lista ordini"""
        # Salva ordini
        self.orders_data = orders
        
        # Pulisce treeview
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        # Aggiunge ordini
        for order in orders:
            # Formatta data
            date_created = order.get('date_created', '')
            if 'T' in date_created:
                date_created = date_created.split('T')[0] + ' ' + date_created.split('T')[1][:5]
                
            # Formatta totale
            total = f"€ {float(order.get('total', 0)):.2f}"
            
            # Status formatting
            status = order.get('status', '').upper()
            
            values = (
                order.get('woo_id', ''),
                order.get('customer_name', order.get('customer_email', '')),
                status,
                total,
                date_created,
                order.get('payment_method_title', '')
            )
            
            item_id = self.tree.insert('', 'end', values=values)
            
            # Colorazione basata su stato
            if status == 'COMPLETED':
                self.tree.set(item_id, 'Stato', '✅ ' + status)
            elif status == 'PROCESSING':
                self.tree.set(item_id, 'Stato', '🔄 ' + status)
            elif status == 'PENDING':
                self.tree.set(item_id, 'Stato', '🔥 ' + status)
            elif status in ['CANCELLED', 'FAILED']:
                self.tree.set(item_id, 'Stato', '❌ ' + status)
                
    def _on_tree_select(self, event):
        """Gestisce selezione ordine"""
        selection = self.tree.selection()
        if selection and self.on_order_select:
            item_id = selection[0]
            order_id = self.tree.item(item_id)['values'][0]
            
            # Trova ordine completo
            selected_order = None
            for order in self.orders_data:
                if str(order.get('woo_id', '')) == str(order_id):
                    selected_order = order
                    break
                    
            if selected_order:
                self.on_order_select(selected_order)
                
    def _show_context_menu(self, event):
        """Mostra menu contestuale"""
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)
            
    def _show_order_details(self):
        """Mostra dettagli ordine"""
        selection = self.tree.selection()
        if selection:
            order_id = self.tree.item(selection[0])['values'][0]
            self.event_generate('<<ShowOrderDetails>>', data=order_id)
            
    def _change_order_status(self):
        """Cambia stato ordine"""
        selection = self.tree.selection()
        if selection:
            order_id = self.tree.item(selection[0])['values'][0]
            self.event_generate('<<ChangeOrderStatus>>', data=order_id)
            
    def _copy_order_id(self):
        """Copia ID ordine negli appunti"""
        selection = self.tree.selection()
        if selection:
            order_id = self.tree.item(selection[0])['values'][0]
            self.clipboard_clear()
            self.clipboard_append(str(order_id))
            messagebox.showinfo("Copiato", f"ID Ordine {order_id} copiato negli appunti")

class DashboardWidget(ttk.Frame):
    """Widget dashboard con grafici e statistiche"""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.stats_data = {}
        self._create_widgets()
        
    def _create_widgets(self):
        """Crea componenti dashboard"""
        # Frame statistiche principali
        stats_frame = ttk.LabelFrame(self, text="Statistiche Principali", padding=10)
        stats_frame.pack(fill='x', padx=5, pady=5)
        
        # KPI Cards
        self.total_orders_var = tk.StringVar(value="0")
        self.total_revenue_var = tk.StringVar(value="€ 0.00")
        self.avg_order_var = tk.StringVar(value="€ 0.00")
        self.pending_orders_var = tk.StringVar(value="0")
        
        # KPI Widgets
        kpi_frame = ttk.Frame(stats_frame)
        kpi_frame.pack(fill='x')
        
        self._create_kpi_card(kpi_frame, "Ordini Totali", self.total_orders_var, 0, 0)
        self._create_kpi_card(kpi_frame, "Fatturato", self.total_revenue_var, 0, 1)
        self._create_kpi_card(kpi_frame, "Ordine Medio", self.avg_order_var, 0, 2)
        self._create_kpi_card(kpi_frame, "In Attesa", self.pending_orders_var, 0, 3)
        
        kpi_frame.grid_columnconfigure(0, weight=1)
        kpi_frame.grid_columnconfigure(1, weight=1)
        kpi_frame.grid_columnconfigure(2, weight=1)
        kpi_frame.grid_columnconfigure(3, weight=1)
        
        # Frame grafici
        charts_frame = ttk.Frame(self)
        charts_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Notebook per grafici
        self.charts_notebook = ttk.Notebook(charts_frame)
        self.charts_notebook.pack(fill='both', expand=True)
        
        # Tab grafico ordini per stato
        self.status_chart_frame = ttk.Frame(self.charts_notebook)
        self.charts_notebook.add(self.status_chart_frame, text="Ordini per Stato")
        
        # Tab grafico andamento temporale
        self.timeline_chart_frame = ttk.Frame(self.charts_notebook)
        self.charts_notebook.add(self.timeline_chart_frame, text="Andamento Temporale")
        
        # Inizializza grafici
        self._init_charts()
        
    def _create_kpi_card(self, parent, title: str, var: tk.StringVar, row: int, col: int):
        """Crea card KPI"""
        card_frame = ttk.LabelFrame(parent, text=title, padding=10)
        card_frame.grid(row=row, column=col, padx=5, pady=5, sticky='ew')
        
        value_label = ttk.Label(card_frame, textvariable=var, 
                              font=('Arial', 16, 'bold'))
        value_label.pack()
        
    def _init_charts(self):
        """Inizializza grafici matplotlib"""
        # Grafico ordini per stato
        self.status_fig = Figure(figsize=(6, 4), dpi=100)
        self.status_ax = self.status_fig.add_subplot(111)
        self.status_canvas = FigureCanvasTkAgg(self.status_fig, self.status_chart_frame)
        self.status_canvas.get_tk_widget().pack(fill='both', expand=True)
        
        # Grafico andamento temporale
        self.timeline_fig = Figure(figsize=(8, 4), dpi=100)
        self.timeline_ax = self.timeline_fig.add_subplot(111)
        self.timeline_canvas = FigureCanvasTkAgg(self.timeline_fig, self.timeline_chart_frame)
        self.timeline_canvas.get_tk_widget().pack(fill='both', expand=True)
        
        # Grafici iniziali vuoti
        self._update_status_chart({})
        self._update_timeline_chart({})
        
    def update_dashboard(self, stats: Dict):
        """Aggiorna dashboard con nuove statistiche"""
        self.stats_data = stats
        
        # Aggiorna KPI
        total_orders = stats.get('total_orders', 0)
        total_revenue = stats.get('total_revenue', 0)
        avg_order = total_revenue / total_orders if total_orders > 0 else 0
        
        self.total_orders_var.set(str(total_orders))
        self.total_revenue_var.set(f"€ {total_revenue:.2f}")
        self.avg_order_var.set(f"€ {avg_order:.2f}")
        
        # Calcola ordini in attesa
        by_status = stats.get('by_status', {})
        pending = by_status.get('pending', 0) + by_status.get('processing', 0)
        self.pending_orders_var.set(str(pending))
        
        # Aggiorna grafici
        self._update_status_chart(by_status)
        self._update_timeline_chart(stats.get('by_date', {}))
        
    def _update_status_chart(self, by_status: Dict):
        """Aggiorna grafico ordini per stato"""
        self.status_ax.clear()
        
        if by_status:
            statuses = list(by_status.keys())
            counts = list(by_status.values())
            
            colors = ['#ff9999', '#66b3ff', '#99ff99', '#ffcc99', '#ff99cc']
            
            self.status_ax.pie(counts, labels=statuses, autopct='%1.1f%%', 
                             colors=colors[:len(statuses)], startangle=90)
            self.status_ax.set_title('Distribuzione Ordini per Stato')
        else:
            self.status_ax.text(0.5, 0.5, 'Nessun dato disponibile', 
                              ha='center', va='center', transform=self.status_ax.transAxes)
            
        self.status_fig.tight_layout()
        self.status_canvas.draw()
        
    def _update_timeline_chart(self, by_date: Dict):
        """Aggiorna grafico andamento temporale"""
        self.timeline_ax.clear()
        
        if by_date:
            dates = sorted(by_date.keys())
            counts = [by_date[date] for date in dates]
            
            self.timeline_ax.plot(dates, counts, marker='o', linewidth=2, markersize=6)
            self.timeline_ax.set_title('Andamento Ordini nel Tempo')
            self.timeline_ax.set_xlabel('Data')
            self.timeline_ax.set_ylabel('Numero Ordini')
            self.timeline_ax.grid(True, alpha=0.3)
            
            # Ruota etichette date se necessario
            if len(dates) > 5:
                self.timeline_ax.tick_params(axis='x', rotation=45)
        else:
            self.timeline_ax.text(0.5, 0.5, 'Nessun dato disponibile', 
                                ha='center', va='center', transform=self.timeline_ax.transAxes)
            
        self.timeline_fig.tight_layout()
        self.timeline_canvas.draw()

class SettingsDialog(tk.Toplevel):
    """Dialog impostazioni applicazione"""
    
    def __init__(self, parent, current_config: Dict, on_save: Callable):
        super().__init__(parent)
        self.parent = parent
        self.on_save = on_save
        self.result = None
        
        self.title("Impostazioni Gestionale Gitemania")
        self.geometry("600x500")
        self.resizable(True, True)
        
        # Modalità modale
        self.transient(parent)
        self.grab_set()
        
        self._create_widgets(current_config)
        
        # Centra finestra
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (600 // 2)
        y = (self.winfo_screenheight() // 2) - (500 // 2)
        self.geometry(f"+{x}+{y}")
        
    def _create_widgets(self, current_config: Dict):
        """Crea componenti dialog"""
        # Notebook per categorie
        notebook = ttk.Notebook(self)
        notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Tab WooCommerce
        woo_frame = ttk.Frame(notebook)
        notebook.add(woo_frame, text="WooCommerce")
        self._create_woocommerce_tab(woo_frame, current_config)
        
        # Tab Supabase
        supabase_frame = ttk.Frame(notebook)
        notebook.add(supabase_frame, text="Database")
        self._create_supabase_tab(supabase_frame, current_config)
        
        # Tab Sincronizzazione
        sync_frame = ttk.Frame(notebook)
        notebook.add(sync_frame, text="Sincronizzazione")
        self._create_sync_tab(sync_frame, current_config)
        
        # Tab Export
        export_frame = ttk.Frame(notebook)
        notebook.add(export_frame, text="Export")
        self._create_export_tab(export_frame, current_config)
        
        # Bottoni
        buttons_frame = ttk.Frame(self)
        buttons_frame.pack(fill='x', padx=10, pady=(0, 10))
        
        ttk.Button(buttons_frame, text="Test Connessioni", 
                  command=self._test_connections).pack(side='left', padx=(0, 10))
        
        ttk.Button(buttons_frame, text="Annulla", 
                  command=self._on_cancel).pack(side='right', padx=(10, 0))
        ttk.Button(buttons_frame, text="Salva", 
                  command=self._on_save).pack(side='right')
        
    def _create_woocommerce_tab(self, parent, config_data):
        """Tab configurazione WooCommerce"""
        frame = ttk.LabelFrame(parent, text="Configurazione API WooCommerce", padding=10)
        frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # URL Store
        ttk.Label(frame, text="URL Store:").grid(row=0, column=0, sticky='w', pady=5)
        self.woo_url_var = tk.StringVar(value=config_data.get('woocommerce', {}).get('base_url', ''))
        ttk.Entry(frame, textvariable=self.woo_url_var, width=50).grid(row=0, column=1, sticky='ew', padx=(10, 0), pady=5)
        
        # Consumer Key
        ttk.Label(frame, text="Consumer Key:").grid(row=1, column=0, sticky='w', pady=5)
        self.woo_key_var = tk.StringVar(value=config.get_encrypted('woocommerce', 'consumer_key', ''))
        ttk.Entry(frame, textvariable=self.woo_key_var, width=50, show='*').grid(row=1, column=1, sticky='ew', padx=(10, 0), pady=5)
        
        # Consumer Secret
        ttk.Label(frame, text="Consumer Secret:").grid(row=2, column=0, sticky='w', pady=5)
        self.woo_secret_var = tk.StringVar(value=config.get_encrypted('woocommerce', 'consumer_secret', ''))
        ttk.Entry(frame, textvariable=self.woo_secret_var, width=50, show='*').grid(row=2, column=1, sticky='ew', padx=(10, 0), pady=5)
        
        frame.grid_columnconfigure(1, weight=1)
        
    def _create_supabase_tab(self, parent, config_data):
        """Tab configurazione Supabase"""
        frame = ttk.LabelFrame(parent, text="Configurazione Database Supabase", padding=10)
        frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # URL
        ttk.Label(frame, text="URL Supabase:").grid(row=0, column=0, sticky='w', pady=5)
        self.supabase_url_var = tk.StringVar(value=config_data.get('supabase', {}).get('url', ''))
        ttk.Entry(frame, textvariable=self.supabase_url_var, width=50).grid(row=0, column=1, sticky='ew', padx=(10, 0), pady=5)
        
        # API Key
        ttk.Label(frame, text="API Key:").grid(row=1, column=0, sticky='w', pady=5)
        self.supabase_key_var = tk.StringVar(value=config.get_encrypted('supabase', 'key', ''))
        ttk.Entry(frame, textvariable=self.supabase_key_var, width=50, show='*').grid(row=1, column=1, sticky='ew', padx=(10, 0), pady=5)
        
        frame.grid_columnconfigure(1, weight=1)
        
    def _create_sync_tab(self, parent, config_data):
        """Tab configurazione sincronizzazione"""
        frame = ttk.LabelFrame(parent, text="Impostazioni Sincronizzazione", padding=10)
        frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Intervallo sync
        ttk.Label(frame, text="Intervallo Polling (secondi):").grid(row=0, column=0, sticky='w', pady=5)
        self.sync_interval_var = tk.IntVar(value=config_data.get('app', {}).get('sync_interval', 30))
        ttk.Spinbox(frame, from_=10, to=300, textvariable=self.sync_interval_var, width=10).grid(row=0, column=1, sticky='w', padx=(10, 0), pady=5)
        
        # Porta webhook
        ttk.Label(frame, text="Porta Webhook:").grid(row=1, column=0, sticky='w', pady=5)
        self.webhook_port_var = tk.IntVar(value=config_data.get('app', {}).get('webhook_port', 5000))
        ttk.Spinbox(frame, from_=3000, to=9999, textvariable=self.webhook_port_var, width=10).grid(row=1, column=1, sticky='w', padx=(10, 0), pady=5)
        
        # Polling abilitato
        self.polling_enabled_var = tk.BooleanVar(value=config_data.get('app', {}).get('polling_enabled', True))
        ttk.Checkbutton(frame, text="Abilita Polling", variable=self.polling_enabled_var).grid(row=2, column=0, columnspan=2, sticky='w', pady=5)
        
    def _create_export_tab(self, parent, config_data):
        """Tab configurazione export"""
        frame = ttk.LabelFrame(parent, text="Impostazioni Export", padding=10)
        frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # Export automatico
        self.auto_export_var = tk.BooleanVar(value=config_data.get('export', {}).get('auto_export', True))
        ttk.Checkbutton(frame, text="Export Automatico Giornaliero", variable=self.auto_export_var).grid(row=0, column=0, columnspan=2, sticky='w', pady=5)
        
        # Ora export
        ttk.Label(frame, text="Ora Export (HH:MM):").grid(row=1, column=0, sticky='w', pady=5)
        self.export_time_var = tk.StringVar(value=config_data.get('app', {}).get('export_time', '00:00'))
        ttk.Entry(frame, textvariable=self.export_time_var, width=10).grid(row=1, column=1, sticky='w', padx=(10, 0), pady=5)
        
        # Formati export
        ttk.Label(frame, text="Formati Export:").grid(row=2, column=0, sticky='nw', pady=5)
        format_frame = ttk.Frame(frame)
        format_frame.grid(row=2, column=1, sticky='w', padx=(10, 0), pady=5)
        
        self.csv_enabled_var = tk.BooleanVar(value=config_data.get('export', {}).get('csv_enabled', True))
        ttk.Checkbutton(format_frame, text="CSV", variable=self.csv_enabled_var).pack(anchor='w')
        
        self.docx_enabled_var = tk.BooleanVar(value=config_data.get('export', {}).get('docx_enabled', True))
        ttk.Checkbutton(format_frame, text="DOCX", variable=self.docx_enabled_var).pack(anchor='w')
        
        # Cartella export
        ttk.Label(frame, text="Cartella Export:").grid(row=3, column=0, sticky='w', pady=5)
        export_path_frame = ttk.Frame(frame)
        export_path_frame.grid(row=3, column=1, sticky='ew', padx=(10, 0), pady=5)
        
        self.export_path_var = tk.StringVar(value=config_data.get('export', {}).get('export_path', 'exports/'))
        ttk.Entry(export_path_frame, textvariable=self.export_path_var, width=35).pack(side='left')
        ttk.Button(export_path_frame, text="Sfoglia", command=self._browse_export_path).pack(side='left', padx=(5, 0))
        
        frame.grid_columnconfigure(1, weight=1)
        
    def _browse_export_path(self):
        """Sfoglia cartella export"""
        path = filedialog.askdirectory(
            title="Seleziona Cartella Export",
            initialdir=self.export_path_var.get()
        )
        if path:
            self.export_path_var.set(path)
            
    def _test_connections(self):
        """Testa connessioni con credenziali inserite"""
        # Crea finestra di test
        test_window = tk.Toplevel(self)
        test_window.title("Test Connessioni")
        test_window.geometry("400x300")
        test_window.transient(self)
        test_window.grab_set()
        
        # Area log
        log_text = ScrolledText(test_window, wrap='word')
        log_text.pack(fill='both', expand=True, padx=10, pady=10)
        
        def log_message(msg):
            log_text.insert('end', f"{datetime.now().strftime('%H:%M:%S')} - {msg}\n")
            log_text.see('end')
            test_window.update()
            
        # Test in thread separato
        def run_tests():
            log_message("Inizio test connessioni...")
            
            # Test WooCommerce
            log_message("Test WooCommerce API...")
            try:
                from woocommerce_api import WooCommerceManager
                woo_manager = WooCommerceManager()
                result = woo_manager.initialize(
                    self.woo_url_var.get(),
                    self.woo_key_var.get(),
                    self.woo_secret_var.get()
                )
                if result:
                    test_result = woo_manager.test_connection()
                    if test_result['success']:
                        log_message("✅ WooCommerce: Connessione riuscita")
                    else:
                        log_message(f"❌ WooCommerce: {test_result.get('error', 'Errore sconosciuto')}")
                else:
                    log_message("❌ WooCommerce: Inizializzazione fallita")
            except Exception as e:
                log_message(f"❌ WooCommerce: Errore - {e}")
                
            # Test Supabase
            log_message("Test Database Supabase...")
            try:
                from supabase_manager import SupabaseManager
                supabase_manager = SupabaseManager()
                result = supabase_manager.initialize(
                    self.supabase_url_var.get(),
                    self.supabase_key_var.get()
                )
                if result:
                    test_result = supabase_manager.test_connection()
                    if test_result['success']:
                        log_message("✅ Supabase: Connessione riuscita")
                    else:
                        log_message(f"❌ Supabase: {test_result.get('error', 'Errore sconosciuto')}")
                else:
                    log_message("❌ Supabase: Inizializzazione fallita")
            except Exception as e:
                log_message(f"❌ Supabase: Errore - {e}")
                
            log_message("Test completati!")
            
        # Avvia test in thread
        test_thread = threading.Thread(target=run_tests, daemon=True)
        test_thread.start()
        
    def _on_save(self):
        """Salva configurazione"""
        try:
            # Valida dati
            if not self.woo_url_var.get().strip():
                messagebox.showerror("Errore", "URL WooCommerce richiesto")
                return
                
            # Prepara configurazione
            new_config = {
                'woocommerce': {
                    'base_url': self.woo_url_var.get().strip(),
                    'version': 'wc/v3'
                },
                'supabase': {
                    'url': self.supabase_url_var.get().strip()
                },
                'app': {
                    'sync_interval': self.sync_interval_var.get(),
                    'export_time': self.export_time_var.get().strip(),
                    'polling_enabled': self.polling_enabled_var.get(),
                    'webhook_port': self.webhook_port_var.get()
                },
                'export': {
                    'auto_export': self.auto_export_var.get(),
                    'csv_enabled': self.csv_enabled_var.get(),
                    'docx_enabled': self.docx_enabled_var.get(),
                    'export_path': self.export_path_var.get().strip()
                }
            }
            
            # Salva credenziali crittografate
            if self.woo_key_var.get().strip():
                config.set_encrypted('woocommerce', 'consumer_key', self.woo_key_var.get().strip())
            if self.woo_secret_var.get().strip():
                config.set_encrypted('woocommerce', 'consumer_secret', self.woo_secret_var.get().strip())
            if self.supabase_key_var.get().strip():
                config.set_encrypted('supabase', 'key', self.supabase_key_var.get().strip())
                
            self.result = new_config
            
            if self.on_save:
                self.on_save(new_config)
                
            self.destroy()
            
        except Exception as e:
            messagebox.showerror("Errore", f"Errore salvataggio configurazione: {e}")
            
    def _on_cancel(self):
        """Annulla modifiche"""
        self.result = None
        self.destroy()
        
class AboutDialog(tk.Toplevel):
    """Dialog About con informazioni applicazione"""
    
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Info Gestionale Gitemania")
        self.geometry("450x350")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        
        self._create_widgets()
        
        # Centra finestra
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (450 // 2)
        y = (self.winfo_screenheight() // 2) - (350 // 2)
        self.geometry(f"+{x}+{y}")
        
    def _create_widgets(self):
        """Crea componenti dialog"""
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill='both', expand=True)
        
        # Logo/Icona (placeholder)
        icon_frame = ttk.Frame(main_frame)
        icon_frame.pack(pady=(0, 20))
        
        icon_label = ttk.Label(icon_frame, text="📦", font=('Arial', 48))
        icon_label.pack()
        
        # Titolo applicazione
        title_label = ttk.Label(main_frame, text="Gestionale Gitemania", 
                              font=('Arial', 18, 'bold'))
        title_label.pack(pady=(0, 10))
        
        # Versione
        version_label = ttk.Label(main_frame, text="Versione 1.0.0", 
                                font=('Arial', 12))
        version_label.pack(pady=(0, 20))
        
        # Descrizione
        desc_text = (
            "Applicazione desktop per la gestione ordini\n"
            "del sito Gitemania.com\n\n"
            "Funzionalità principali:\n"
            "• Sincronizzazione real-time con WooCommerce\n"
            "• Database Supabase per storage sicuro\n"
            "• Export automatico CSV e DOCX\n"
            "• Dashboard con statistiche e grafici\n"
            "• Gestione ordini e clienti"
        )
        
        desc_label = ttk.Label(main_frame, text=desc_text, 
                             font=('Arial', 10), justify='left')
        desc_label.pack(pady=(0, 20))
        
        # Branding TechExpresso
        brand_frame = ttk.LabelFrame(main_frame, text="Sviluppatore", padding=10)
        brand_frame.pack(fill='x', pady=(0, 20))
        
        brand_text = (
            "Sviluppato da TechExpresso\n"
            "Soluzioni software professionali\n"
            "www.techexpresso.it"
        )
        
        brand_label = ttk.Label(brand_frame, text=brand_text, 
                              font=('Arial', 10, 'italic'), 
                              foreground='#0066cc')
        brand_label.pack()
        
        # Bottone chiudi
        ttk.Button(main_frame, text="Chiudi", 
                  command=self.destroy).pack(pady=(10, 0))
