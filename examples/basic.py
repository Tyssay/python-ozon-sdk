"""Read seller account information using environment credentials."""
import os

from ozon_sdk import Client, ClientOptions

client = Client(
    os.environ["OZON_CLIENT_ID"],
    os.environ["OZON_API_KEY"],
    ClientOptions(timeout=30),
)
seller = client.seller.SellerInfo()
print(seller.company.name)
