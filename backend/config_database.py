"""
Configuration database module for storing app settings and credentials
"""
import os
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import Dict, Any, Optional
import json
from datetime import datetime

class ConfigDatabase:
    """Database manager for application configuration"""
    
    def __init__(self):
        self.connection = None
        self._connect()
        self._create_tables()
    
    def _connect(self):
        """Connect to PostgreSQL database"""
        try:
            self.connection = psycopg2.connect(
                host=os.getenv('POSTGRES_HOST', 'rag-postgres'),
                port=os.getenv('POSTGRES_PORT', '5432'),
                database=os.getenv('POSTGRES_DB', 'ragdb'),
                user=os.getenv('POSTGRES_USER', 'raguser'),
                password=os.getenv('POSTGRES_PASSWORD', 'rag_secure_password')
            )
            print("✅ Configuration database connected")
        except Exception as e:
            print(f"❌ Failed to connect to configuration database: {e}")
            self.connection = None
    
    def _create_tables(self):
        """Create configuration tables if they don't exist"""
        if not self.connection:
            return
        
        try:
            cursor = self.connection.cursor()
            
            # Dropbox configuration table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS dropbox_config (
                    id SERIAL PRIMARY KEY,
                    app_key VARCHAR(255) NOT NULL,
                    app_secret VARCHAR(255) NOT NULL,
                    redirect_uri VARCHAR(500) NOT NULL,
                    access_token TEXT,
                    refresh_token TEXT,
                    token_expires_at TIMESTAMP,
                    account_name VARCHAR(255),
                    account_email VARCHAR(255),
                    account_id VARCHAR(255),
                    is_active BOOLEAN DEFAULT true,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Add account_id column if it doesn't exist (migration)
            cursor.execute("""
                ALTER TABLE dropbox_config 
                ADD COLUMN IF NOT EXISTS account_id VARCHAR(255)
            """)
            
            # MongoDB configuration table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS mongodb_config (
                    id SERIAL PRIMARY KEY,
                    connection_string TEXT NOT NULL,
                    database_name VARCHAR(255),
                    collections_count INTEGER,
                    is_active BOOLEAN DEFAULT true,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Application settings table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS app_settings (
                    id SERIAL PRIMARY KEY,
                    setting_key VARCHAR(255) UNIQUE NOT NULL,
                    setting_value TEXT,
                    setting_type VARCHAR(50) DEFAULT 'string',
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            self.connection.commit()
            cursor.close()
            print("✅ Configuration tables created/verified")
            
        except Exception as e:
            print(f"❌ Failed to create configuration tables: {e}")
            if self.connection:
                self.connection.rollback()
    
    def get_dropbox_config(self) -> Optional[Dict[str, Any]]:
        """Get active Dropbox configuration"""
        if not self.connection:
            return None
        
        try:
            cursor = self.connection.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT * FROM dropbox_config 
                WHERE is_active = true 
                ORDER BY updated_at DESC 
                LIMIT 1
            """)
            result = cursor.fetchone()
            cursor.close()
            
            if result:
                return dict(result)
            return None
            
        except Exception as e:
            print(f"❌ Failed to get Dropbox config: {e}")
            return None
    
    def save_dropbox_config(self, config: Dict[str, Any]) -> bool:
        """Save Dropbox configuration"""
        if not self.connection:
            return False
        
        try:
            cursor = self.connection.cursor()
            
            # Deactivate existing configs
            cursor.execute("UPDATE dropbox_config SET is_active = false")
            
            # Insert new config
            cursor.execute("""
                INSERT INTO dropbox_config (
                    app_key, app_secret, redirect_uri, access_token, 
                    refresh_token, token_expires_at, account_name, 
                    account_email, account_id, is_active, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                config.get('app_key'),
                config.get('app_secret'),
                config.get('redirect_uri'),
                config.get('access_token'),
                config.get('refresh_token'),
                config.get('token_expires_at'),
                config.get('account_name'),
                config.get('account_email'),
                config.get('account_id'),
                True,
                datetime.now()
            ))
            
            self.connection.commit()
            cursor.close()
            print("✅ Dropbox configuration saved")
            return True
            
        except Exception as e:
            print(f"❌ Failed to save Dropbox config: {e}")
            if self.connection:
                self.connection.rollback()
            return False
    
    def update_dropbox_tokens(self, access_token: str, refresh_token: str = None, 
                            expires_at: datetime = None, account_name: str = None, 
                            account_email: str = None, account_id: str = None) -> bool:
        """Update Dropbox tokens for active configuration"""
        if not self.connection:
            return False
        
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                UPDATE dropbox_config 
                SET access_token = %s, refresh_token = %s, token_expires_at = %s,
                    account_name = %s, account_email = %s, account_id = %s, updated_at = %s
                WHERE is_active = true
            """, (access_token, refresh_token, expires_at, account_name, account_email, account_id, datetime.now()))
            
            self.connection.commit()
            cursor.close()
            print("✅ Dropbox tokens updated")
            return True
            
        except Exception as e:
            print(f"❌ Failed to update Dropbox tokens: {e}")
            if self.connection:
                self.connection.rollback()
            return False
    
    def get_app_setting(self, key: str) -> Optional[str]:
        """Get application setting by key"""
        if not self.connection:
            return None
        
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT setting_value FROM app_settings WHERE setting_key = %s", (key,))
            result = cursor.fetchone()
            cursor.close()
            
            return result[0] if result else None
            
        except Exception as e:
            print(f"❌ Failed to get app setting {key}: {e}")
            return None
    
    def set_app_setting(self, key: str, value: str, setting_type: str = 'string', 
                       description: str = None) -> bool:
        """Set application setting"""
        if not self.connection:
            return False
        
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                INSERT INTO app_settings (setting_key, setting_value, setting_type, description, updated_at)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (setting_key) 
                DO UPDATE SET 
                    setting_value = EXCLUDED.setting_value,
                    setting_type = EXCLUDED.setting_type,
                    description = EXCLUDED.description,
                    updated_at = EXCLUDED.updated_at
            """, (key, value, setting_type, description, datetime.now()))
            
            self.connection.commit()
            cursor.close()
            print(f"✅ App setting {key} saved")
            return True
            
        except Exception as e:
            print(f"❌ Failed to set app setting {key}: {e}")
            if self.connection:
                self.connection.rollback()
            return False
    
    def get_mongodb_config(self) -> Optional[Dict[str, Any]]:
        """Get active MongoDB configuration"""
        if not self.connection:
            return None
        
        try:
            cursor = self.connection.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT * FROM mongodb_config 
                WHERE is_active = true 
                ORDER BY updated_at DESC 
                LIMIT 1
            """)
            result = cursor.fetchone()
            cursor.close()
            
            if result:
                return dict(result)
            return None
            
        except Exception as e:
            print(f"❌ Failed to get MongoDB config: {e}")
            return None
    
    def save_mongodb_config(self, config: Dict[str, Any]) -> bool:
        """Save MongoDB configuration"""
        if not self.connection:
            return False
        
        try:
            cursor = self.connection.cursor()
            
            # Deactivate existing configs
            cursor.execute("UPDATE mongodb_config SET is_active = false")
            
            # Insert new config
            cursor.execute("""
                INSERT INTO mongodb_config (
                    connection_string, database_name, collections_count, 
                    is_active, updated_at
                ) VALUES (%s, %s, %s, %s, %s)
            """, (
                config.get('connection_string'),
                config.get('database_name'),
                config.get('collections_count'),
                True,
                datetime.now()
            ))
            
            self.connection.commit()
            cursor.close()
            print("✅ MongoDB configuration saved")
            return True
            
        except Exception as e:
            print(f"❌ Failed to save MongoDB config: {e}")
            if self.connection:
                self.connection.rollback()
            return False
    
    def delete_mongodb_config(self) -> bool:
        """Delete MongoDB configuration"""
        if not self.connection:
            return False
        
        try:
            cursor = self.connection.cursor()
            cursor.execute("DELETE FROM mongodb_config")
            
            self.connection.commit()
            cursor.close()
            print("✅ MongoDB configuration deleted")
            return True
            
        except Exception as e:
            print(f"❌ Failed to delete MongoDB config: {e}")
            if self.connection:
                self.connection.rollback()
            return False
    
    def delete_dropbox_config(self) -> bool:
        """Delete Dropbox configuration"""
        if not self.connection:
            return False
        
        try:
            cursor = self.connection.cursor()
            cursor.execute("DELETE FROM dropbox_config")
            self.connection.commit()
            print("✅ Dropbox configuration deleted")
            return True
            
        except Exception as e:
            print(f"❌ Failed to delete Dropbox config: {e}")
            if self.connection:
                self.connection.rollback()
            return False
    
    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            print("✅ Configuration database connection closed")

# Global instance
config_db = ConfigDatabase()
