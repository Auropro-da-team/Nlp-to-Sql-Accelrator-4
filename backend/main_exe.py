import argparse
import uvicorn
from fas_ap import app
from main import run_cli


if __name__ == "__main__":
    import argparse
    import uvicorn
    
    parser = argparse.ArgumentParser(description='BigQuery NLP-to-SQL Chatbot')
    parser.add_argument('--mode', choices=['cli', 'api', 'setup'], default='cli', 
                       help='Run mode: cli (command line), api (web server), or setup (test configuration)')
    parser.add_argument('--host', default='0.0.0.0', help='API host (default: 0.0.0.0)')
    parser.add_argument('--port', type=int, default=8080, help='API port (default: 8080)')
    parser.add_argument('--reload', action='store_true', help='Enable auto-reload for development')
    
    args = parser.parse_args()
    
    # if args.mode == 'setup':
    #     setup_and_test()
    if args.mode == 'cli':
        run_cli()
    elif args.mode == 'api':
        print("Starting BigQuery NLP-to-SQL Chatbot API...")
        uvicorn.run(app, host=args.host, port=args.port, reload=args.reload)
    else:
        print("Invalid mode. Use --help for options.")