import json
import os

# Må endre til engelsk, både kommentarer og utinformasjon
class HTMLReporter:
    @staticmethod
    def generate_report(state_file: str, output_file: str = "report.html"):
        if not os.path.exists(state_file):
            print("[FEIL] Finner ikke state-fil å generere rapport fra.")
            return

        with open(state_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        results = data.get("results", [])
        errors = data.get("errors", [])

        # Konverter data til JS-variabler
        results_js = json.dumps(results)
        errors_js = json.dumps(errors)

        html_template = f"""
        <!DOCTYPE html>
        <html lang="no">
        <head>
            <meta charset="UTF-8">
            <title>SpiderWebCrawling Rapport</title>
            <link href="https://cdn.datatables.net/1.13.6/css/jquery.dataTables.min.css" rel="stylesheet">
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; background: #f4f4f9; }}
                h1, h2 {{ color: #333; }}
                .container {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
                .status-200 {{ color: green; font-weight: bold; }}
                .status-err {{ color: red; font-weight: bold; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>SpiderWebCrawling Rapport</h1>
                <p>Totalt besøkt: {len(results)} | Totalt antall feil: {len(errors)}</p>
                
                <h2>Vellykkede forespørsler</h2>
                <table id="resultsTable" class="display" style="width:100%">
                    <thead>
                        <tr>
                            <th>URL</th>
                            <th>Status</th>
                            <th>Innholdstype</th>
                            <th>Dybde</th>
                        </tr>
                    </thead>
                    <tbody></tbody>
                </table>
            </div>

            <script src="https://code.jquery.com/jquery-3.7.0.min.js"></script>
            <script src="https://cdn.datatables.net/1.13.6/js/jquery.dataTables.min.js"></script>
            <script>
                const resultsData = {results_js};
                
                $(document).ready(function() {{
                    $('#resultsTable').DataTable({{
                        data: resultsData,
                        columns: [
                            {{ data: 'url', render: function(data) {{ return '<a href="'+data+'" target="_blank">'+data+'</a>'; }} }},
                            {{ data: 'status', render: function(data) {{ 
                                return data == 200 ? '<span class="status-200">'+data+'</span>' : '<span class="status-err">'+data+'</span>'; 
                            }} }},
                            {{ data: 'type' }},
                            {{ data: 'depth' }}
                        ],
                        pageLength: 50
                    }});
                }});
            </script>
        </body>
        </html>
        """

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_template)
        print(f"[*] Interaktiv rapport generert: {output_file}")