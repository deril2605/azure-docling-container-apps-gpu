from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

load_dotenv()

cred = DefaultAzureCredential()
tok = cred.get_token("https://management.azure.com/.default")
print("Auth OK, expires:", tok.expires_on)
