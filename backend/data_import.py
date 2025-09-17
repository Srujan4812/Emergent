import asyncio
import pandas as pd
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
from datetime import datetime
import logging

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def import_namaste_codes():
    """Import NAMASTE codes from cleaned CSV into MongoDB"""
    
    # Connect to MongoDB
    mongo_url = os.getenv('MONGO_URL')
    db_name = os.getenv('DB_NAME')
    
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]
    
    try:
        # Load cleaned CSV
        df = pd.read_csv('namaste_codes_clean.csv')
        logger.info(f"Loading {len(df)} NAMASTE codes...")
        
        # Clear existing data
        await db.namaste_codes.delete_many({})
        logger.info("Cleared existing NAMASTE codes")
        
        # Convert DataFrame to documents
        documents = []
        for _, row in df.iterrows():
            doc = {
                'code': row['Code'],
                'disorder_name': row['Disorder_Name'],
                'description': row['Description'],
                'category': row['Category'],
                'system': row['System'],
                'sanskrit_term': row.get('Sanskrit_Term', ''),
                'age_group': row.get('Age_Group', 'All'),
                'gender': row.get('Gender', 'All'),
                'clinical_usage': row.get('Clinical_Usage', ''),
                'prevalence': row.get('Prevalence', ''),
                'treatment_priority': row.get('Treatment_Priority', ''),
                'existing_icd11_mapping': row.get('ICD11_Bio_Mapping', ''),
                'created_date': datetime.utcnow(),
                'search_terms': [
                    str(row['Disorder_Name']).lower(),
                    str(row['Description']).lower(),
                    str(row.get('Sanskrit_Term', '')).lower(),
                    str(row['Code']).lower()
                ]
            }
            documents.append(doc)
        
        # Insert in batches
        batch_size = 1000
        for i in range(0, len(documents), batch_size):
            batch = documents[i:i + batch_size]
            await db.namaste_codes.insert_many(batch)
            logger.info(f"Inserted batch {i//batch_size + 1}/{(len(documents) + batch_size - 1)//batch_size}")
        
        # Create indexes for efficient searching
        await db.namaste_codes.create_index([('code', 1)], unique=True)
        await db.namaste_codes.create_index([('disorder_name', 'text'), ('description', 'text'), ('sanskrit_term', 'text')])
        await db.namaste_codes.create_index([('search_terms', 1)])
        await db.namaste_codes.create_index([('category', 1)])
        
        logger.info("Created search indexes")
        
        # Verify import
        count = await db.namaste_codes.count_documents({})
        logger.info(f"Successfully imported {count} NAMASTE codes")
        
        # Show sample codes by category
        categories = await db.namaste_codes.distinct('category')
        logger.info(f"Categories found: {categories}")
        
        for category in categories[:3]:  # Show first 3 categories
            sample = await db.namaste_codes.find({'category': category}).limit(2).to_list(length=2)
            logger.info(f"Sample from {category}:")
            for code in sample:
                logger.info(f"  {code['code']}: {code['disorder_name']}")
        
    except Exception as e:
        logger.error(f"Error importing NAMASTE codes: {e}")
        raise
    finally:
        client.close()

if __name__ == "__main__":
    asyncio.run(import_namaste_codes())