
#!/usr/bin/env python3
"""
Simple Terminal-based Database Query App
Allows users to ask questions in natural language about a PostgreSQL database
"""

import google.generativeai as genai
import psycopg2
from psycopg2 import sql

# Configuration
# Add your GEMINI API key below 
GOOGLE_API_KEY = "xxxxxxxxxxxxxxxxxxxxxxxxxxxxx" 
genai.configure(api_key=GOOGLE_API_KEY)
model = genai.GenerativeModel('gemini-2.5-flash')

DB_CONFIG = {
    "host": "localhost",
    "database": "pg",
    "user": "postgres",
    "password": "postgres"
}


def generate_text(prompt):
    """Generate text using Gemini AI model."""
    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return f"Error generating text: {str(e)}"


def prompt_to_sql(user_prompt):
    """Convert natural language prompt to SQL query."""
    enhanced_prompt = f"""Convert the following natural language question to a SQL query for a PostgreSQL database.
The database has a table called 'public.employees'.

Question: {user_prompt}

Return ONLY the SQL query without any explanation, markdown formatting, or code blocks.
Just the plain SQL query."""
    
    response = generate_text(enhanced_prompt)
    # Clean response
    cleaned = response.strip().replace('```sql', '').replace('```', '').strip()
    return cleaned


def execute_query(sql_query):
    """Execute SQL query and return results."""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # Get column names
        cursor.execute(sql_query)
        
        # Get column names if available
        col_names = [desc[0] for desc in cursor.description] if cursor.description else []
        
        # Fetch data
        data = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return {
            "success": True, 
            "data": data, 
            "columns": col_names,
            "row_count": len(data)
        }
    except Exception as e:
        return {
            "success": False, 
            "error": str(e)
        }


def check_connection():
    """Check database connection."""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute("SELECT version();")
        version = cursor.fetchone()
        cursor.close()
        conn.close()
        return {"connected": True, "version": version[0] if version else "Unknown"}
    except Exception as e:
        return {"connected": False, "error": str(e)}


def get_tables():
    """Get all tables in public schema."""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name
        """)
        tables = cursor.fetchall()
        cursor.close()
        conn.close()
        return {"success": True, "tables": [t[0] for t in tables]}
    except Exception as e:
        return {"success": False, "error": str(e)}


def format_table(data, columns):
    """Format query results as a nice table."""
    if not data:
        return "No results found."
    
    # Calculate column widths
    col_widths = [len(col) for col in columns]
    for row in data:
        for i, val in enumerate(row):
            val_str = str(val) if val is not None else "NULL"
            col_widths[i] = max(col_widths[i], len(val_str))
    
    # Create separator line
    separator = "+" + "+".join(["-" * (w + 2) for w in col_widths]) + "+"
    
    # Create header
    header = "|" + "|".join([f" {col:<{col_widths[i]}} " for i, col in enumerate(columns)]) + "|"
    
    # Create rows
    rows = []
    for row in data:
        row_str = "|" + "|".join([
            f" {str(val) if val is not None else 'NULL':<{col_widths[i]}} " 
            for i, val in enumerate(row)
        ]) + "|"
        rows.append(row_str)
    
    # Combine all parts
    result = [separator, header, separator]
    result.extend(rows)
    result.append(separator)
    
    return "\n".join(result)


def print_banner():
    """Print welcome banner."""
    print("\n" + "=" * 70)
    print(" " * 15 + "DATABASE QUERY ASSISTANT")
    print("=" * 70)
    print("\nAsk questions about your PostgreSQL database in natural language!")
    print("\nCommands:")
    print("  - Type your question to query the database")
    print("  - 'tables' - List all available tables")
    print("  - 'status' - Check database connection")
    print("  - 'exit' or 'quit' - Exit the program")
    print("=" * 70 + "\n")


def main():
    """Main application loop."""
    print_banner()
    
    # Check database connection on startup
    print("Checking database connection...")
    conn_status = check_connection()
    
    if conn_status["connected"]:
        print(f"✓ Connected to PostgreSQL database")
        print(f"  {conn_status['version'][:80]}...\n")
    else:
        print(f"✗ Failed to connect to database")
        print(f"  Error: {conn_status.get('error', 'Unknown error')}")
        print("\nPlease check your database configuration and try again.")
        return
    
    # Main loop
    while True:
        try:
            # Get user input
            user_input = input("\n🔍 Your question: ").strip()
            
            if not user_input:
                continue
            
            # Handle commands
            if user_input.lower() in ['exit', 'quit', 'q']:
                print("\n👋 Goodbye!\n")
                break
            
            elif user_input.lower() == 'status':
                status = check_connection()
                if status["connected"]:
                    print("\n✓ Database connection is active")
                else:
                    print(f"\n✗ Database connection failed: {status.get('error', 'Unknown error')}")
                continue
            
            elif user_input.lower() == 'tables':
                print("\n📋 Fetching tables...")
                result = get_tables()
                if result["success"]:
                    print(f"\nTables in public schema ({len(result['tables'])} found):")
                    for table in result["tables"]:
                        print(f"  • {table}")
                else:
                    print(f"\n✗ Failed to fetch tables: {result['error']}")
                continue
            
            # Process natural language query
            print("\n💭 Generating SQL query...")
            sql_query = prompt_to_sql(user_input)
            print(f"\n📝 SQL: {sql_query}")
            
            print("\n⚙️  Executing query...")
            result = execute_query(sql_query)
            
            if result["success"]:
                print(f"\n✓ Query successful! ({result['row_count']} rows)")
                print("\n" + format_table(result['data'], result['columns']))
            else:
                print(f"\n✗ Query failed: {result['error']}")
                print("\nTry rephrasing your question or check the table structure.")
        
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!\n")
            break
        except Exception as e:
            print(f"\n✗ An error occurred: {str(e)}")
            print("Please try again.\n")


if __name__ == "__main__":
    main()

