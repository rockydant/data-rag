#!/usr/bin/env python3
"""
Database Export Script for Onyx
Exports data from various databases (PostgreSQL, MySQL, MongoDB) to Onyx for RAG indexing.
"""

import os
import json
import requests
import argparse
import psycopg2
import pymongo
from datetime import datetime
from typing import Dict, List, Any, Optional
from sqlalchemy import create_engine, text

class DatabaseExporter:
    def __init__(self, onyx_api_url: str = "http://localhost:8081"):
        self.onyx_api_url = onyx_api_url
    
    def send_to_onyx(self, title: str, content: str, metadata: Dict) -> bool:
        """Send document to Onyx for indexing"""
        try:
            response = requests.post(
                f"{self.onyx_api_url}/api/documents",
                json={
                    "title": title,
                    "content": content,
                    "source": "database_export",
                    "metadata": metadata
                }
            )
            response.raise_for_status()
            return True
        except Exception as e:
            print(f"Error sending to Onyx: {e}")
            return False
    
    def export_postgresql(self, connection_string: str, tables: List[str] = None):
        """Export PostgreSQL database to Onyx"""
        print("Exporting PostgreSQL database...")
        
        engine = create_engine(connection_string)
        
        with engine.connect() as conn:
            # Get all tables if not specified
            if not tables:
                result = conn.execute(text("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                """))
                tables = [row[0] for row in result]
            
            for table in tables:
                print(f"Exporting table: {table}")
                
                # Get table schema
                schema_result = conn.execute(text("""
                    SELECT column_name, data_type, is_nullable
                    FROM information_schema.columns
                    WHERE table_name = :table_name
                    ORDER BY ordinal_position
                """), {"table_name": table})
                
                schema_info = []
                for row in schema_result:
                    schema_info.append(f"- {row[0]} ({row[1]}) {'NULL' if row[2] == 'YES' else 'NOT NULL'}")
                
                # Get sample data (limit to 100 rows)
                data_result = conn.execute(text(f"SELECT * FROM {table} LIMIT 100"))
                rows = data_result.fetchall()
                columns = data_result.keys()
                
                content = f"""
Table: {table}
Schema:
{chr(10).join(schema_info)}

Sample Data ({len(rows)} rows):
"""
                
                for row in rows:
                    row_data = dict(zip(columns, row))
                    content += f"\n{json.dumps(row_data, indent=2, default=str)}"
                
                metadata = {
                    "type": "database_table",
                    "database": "postgresql",
                    "table": table,
                    "row_count": len(rows),
                    "exported_at": datetime.now().isoformat()
                }
                
                self.send_to_onyx(
                    title=f"PostgreSQL Table: {table}",
                    content=content,
                    metadata=metadata
                )
    
    def export_mongodb(self, connection_string: str, database: str, collections: List[str] = None):
        """Export MongoDB database to Onyx"""
        print("Exporting MongoDB database...")
        
        client = pymongo.MongoClient(connection_string)
        db = client[database]
        
        # Get all collections if not specified
        if not collections:
            collections = db.list_collection_names()
        
        for collection_name in collections:
            print(f"Exporting collection: {collection_name}")
            collection = db[collection_name]
            
            # Get collection stats
            stats = db.command("collStats", collection_name)
            
            # Get sample documents (limit to 50)
            sample_docs = list(collection.find().limit(50))
            
            content = f"""
Collection: {collection_name}
Document Count: {stats.get('count', 0)}
Average Document Size: {stats.get('avgObjSize', 0)} bytes
Total Size: {stats.get('size', 0)} bytes

Sample Documents ({len(sample_docs)} docs):
"""
            
            for doc in sample_docs:
                # Remove _id for cleaner output
                doc_copy = doc.copy()
                doc_copy.pop('_id', None)
                content += f"\n{json.dumps(doc_copy, indent=2, default=str)}"
            
            metadata = {
                "type": "database_collection",
                "database": "mongodb",
                "collection": collection_name,
                "document_count": stats.get('count', 0),
                "exported_at": datetime.now().isoformat()
            }
            
            self.send_to_onyx(
                title=f"MongoDB Collection: {collection_name}",
                content=content,
                metadata=metadata
            )
    
    def export_mysql(self, connection_string: str, tables: List[str] = None):
        """Export MySQL database to Onyx"""
        print("Exporting MySQL database...")
        
        engine = create_engine(connection_string)
        
        with engine.connect() as conn:
            # Get all tables if not specified
            if not tables:
                result = conn.execute(text("SHOW TABLES"))
                tables = [row[0] for row in result]
            
            for table in tables:
                print(f"Exporting table: {table}")
                
                # Get table schema
                schema_result = conn.execute(text(f"DESCRIBE {table}"))
                schema_info = []
                for row in schema_result:
                    schema_info.append(f"- {row[0]} ({row[1]}) {'NULL' if row[2] == 'YES' else 'NOT NULL'}")
                
                # Get sample data (limit to 100 rows)
                data_result = conn.execute(text(f"SELECT * FROM {table} LIMIT 100"))
                rows = data_result.fetchall()
                columns = data_result.keys()
                
                content = f"""
Table: {table}
Schema:
{chr(10).join(schema_info)}

Sample Data ({len(rows)} rows):
"""
                
                for row in rows:
                    row_data = dict(zip(columns, row))
                    content += f"\n{json.dumps(row_data, indent=2, default=str)}"
                
                metadata = {
                    "type": "database_table",
                    "database": "mysql",
                    "table": table,
                    "row_count": len(rows),
                    "exported_at": datetime.now().isoformat()
                }
                
                self.send_to_onyx(
                    title=f"MySQL Table: {table}",
                    content=content,
                    metadata=metadata
                )

def main():
    parser = argparse.ArgumentParser(description="Export database data to Onyx")
    parser.add_argument("--onyx-api-url", default="http://localhost:8081", help="Onyx API URL")
    
    subparsers = parser.add_subparsers(dest="database", help="Database type")
    
    # PostgreSQL
    postgres_parser = subparsers.add_parser("postgresql", help="Export PostgreSQL database")
    postgres_parser.add_argument("--connection-string", required=True, help="PostgreSQL connection string")
    postgres_parser.add_argument("--tables", nargs="+", help="Specific tables to export")
    
    # MongoDB
    mongo_parser = subparsers.add_parser("mongodb", help="Export MongoDB database")
    mongo_parser.add_argument("--connection-string", required=True, help="MongoDB connection string")
    mongo_parser.add_argument("--database", required=True, help="Database name")
    mongo_parser.add_argument("--collections", nargs="+", help="Specific collections to export")
    
    # MySQL
    mysql_parser = subparsers.add_parser("mysql", help="Export MySQL database")
    mysql_parser.add_argument("--connection-string", required=True, help="MySQL connection string")
    mysql_parser.add_argument("--tables", nargs="+", help="Specific tables to export")
    
    args = parser.parse_args()
    
    if not args.database:
        parser.print_help()
        return
    
    exporter = DatabaseExporter(args.onyx_api_url)
    
    if args.database == "postgresql":
        exporter.export_postgresql(args.connection_string, args.tables)
    elif args.database == "mongodb":
        exporter.export_mongodb(args.connection_string, args.database, args.collections)
    elif args.database == "mysql":
        exporter.export_mysql(args.connection_string, args.tables)
    
    print("Export completed!")

if __name__ == "__main__":
    main()
