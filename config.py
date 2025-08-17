#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Configurazione globale per Gestionale Gitemania PORTABLE
Sviluppato da TechExpresso
Versione Standalone con gestione cartelle relative
"""

import os
import sys
import json
from typing import Dict, Any
from cryptography.fernet import Fernet

class Config:
    """Gestione configurazione applicazione portable"""
    
    def __init__(self):
        # Determina directory di base per versione portable
        if getattr(sys, 'frozen', False):
            # Applicazione compilata con PyInstaller
            self.base_dir = os.path.dirname(sys.executable)
        else:
            # Sviluppo
            self.base_dir = os.path.dirname(os.path.abspath(__file__))
            
        # Cartelle relative alla directory dell'eseguibile
        self.data_dir = os.path.join(self.base_dir, 'data')
        self.exports_dir = os.path.join(self.base_dir, 'exports')
        self.logs_dir = os.path.join(self.base_dir, 'logs')
        
        # File di configurazione
        self.config_file = os.path.join(self.data_dir, "config.json")
        self.key_file = os.path.join(self.data_dir, "app.key")
        self.db_file = os.path.join(self.data_dir, "gitemania.db")
        
        # Crea cartelle se non esistono
        self._ensure_directories()
        self._fernet = None
        self.default_config = {
            "woocommerce": {
                "base_url": "",
                "consumer_key": "",
                "consumer_secret": "",
                "version": "wc/v3"
            },
            "app": {
                "sync_interval": 30,  # secondi
                "export_time": "00:00",  # formato HH:MM
                "polling_enabled": True,
                "webhook_port": 5000,
                "per_page": 50,
                "first_run": True,
                "use_local_db": True,  # Sempre True per versione portable
                "auto_backup": True
            },
            "export": {
                "csv_enabled": True,
                "docx_enabled": True,
                "auto_export": True,
                "export_path": self.exports_dir
            },
            "database": {
                "type": "sqlite",
                "file": self.db_file
            }
        }
        self._load_or_create_config()
        
    def _ensure_directories(self):
        """Crea cartelle necessarie per versione portable"""
        for directory in [self.data_dir, self.exports_dir, self.logs_dir]:
            if not os.path.exists(directory):
                os.makedirs(directory, exist_ok=True)
                print(f"📁 Cartella creata: {directory}")
                
    def get_database_path(self) -> str:
        """Restituisce percorso database SQLite"""
        return self.db_file
        
    def get_exports_dir(self) -> str:
        """Restituisce directory export"""
        return self.exports_dir
        
    def get_logs_dir(self) -> str:
        """Restituisce directory log"""
        return self.logs_dir
        
    def is_portable_mode(self) -> bool:
        """Verifica se in modalità portable"""
        return getattr(sys, 'frozen', False)
        
    def _get_fernet(self):
        """Inizializza o recupera chiave crittografia"""
        if self._fernet is None:
            if os.path.exists(self.key_file):
                with open(self.key_file, 'rb') as f:
                    key = f.read()
            else:
                key = Fernet.generate_key()
                with open(self.key_file, 'wb') as f:
                    f.write(key)
            self._fernet = Fernet(key)
        return self._fernet
        
    def _load_or_create_config(self):
        """Carica configurazione o crea default"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    self.config = json.load(f)
                    # Merge con default per nuove chiavi
                    self._merge_default_config()
            except Exception as e:
                print(f"Errore caricamento config: {e}")
                self.config = self.default_config.copy()
        else:
            self.config = self.default_config.copy()
            self.save_config()
            
    def _merge_default_config(self):
        """Aggiunge chiavi default mancanti"""
        def merge_dict(default, current):
            for key, value in default.items():
                if key not in current:
                    current[key] = value
                elif isinstance(value, dict) and isinstance(current[key], dict):
                    merge_dict(value, current[key])
        merge_dict(self.default_config, self.config)
        
    def save_config(self):
        """Salva configurazione su file"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Errore salvataggio config: {e}")
            
    def get(self, section: str, key: str = None, default=None):
        """Recupera valore configurazione"""
        if key is None:
            return self.config.get(section, default)
        return self.config.get(section, {}).get(key, default)
        
    def set(self, section: str, key: str, value: Any):
        """Imposta valore configurazione"""
        if section not in self.config:
            self.config[section] = {}
        self.config[section][key] = value
        
    def encrypt_value(self, value: str) -> str:
        """Crittografa valore sensibile"""
        fernet = self._get_fernet()
        return fernet.encrypt(value.encode()).decode()
        
    def decrypt_value(self, encrypted_value: str) -> str:
        """Decrittografa valore sensibile"""
        try:
            fernet = self._get_fernet()
            return fernet.decrypt(encrypted_value.encode()).decode()
        except:
            return ""
            
    def set_encrypted(self, section: str, key: str, value: str):
        """Imposta valore crittografato"""
        encrypted = self.encrypt_value(value)
        self.set(section, key, encrypted)
        
    def get_encrypted(self, section: str, key: str, default="") -> str:
        """Recupera valore decrittografato"""
        encrypted = self.get(section, key, "")
        if encrypted:
            return self.decrypt_value(encrypted)
        return default

# Istanza globale
config = Config()
