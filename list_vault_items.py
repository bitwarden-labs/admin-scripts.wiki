import requests

URL = 'http://localhost:8087/list/object/items'

def list_vault_items():

    response = requests.get(URL, headers={})
    
    if response.status_code == 200:
        resp = response.json()['data']
        for item in resp['data']:                    
            print(item['name'])
    else:
        print(f"Failed to retrieve items: {response.text}")

if __name__ == "__main__":
    list_vault_items()