import requests
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("ETHERSCAN_API_KEY")

BASE_URL = "https://api.etherscan.io/v2/api"


def get_abi(address):

    params = {
        "chainid":1,
        "module":"contract",
        "action":"getabi",
        "address":address,
        "apikey":API_KEY
    }

    r = requests.get(BASE_URL, params=params)

    return r.json()


def get_source(address):

    params = {
        "chainid":1,
        "module":"contract",
        "action":"getsourcecode",
        "address":address,
        "apikey":API_KEY
    }

    r = requests.get(BASE_URL, params=params)

    return r.json()


def get_normal_transactions(address):

    params = {
        "chainid":1,
        "module":"account",
        "action":"txlist",
        "address":address,
        "startblock":0,
        "endblock":99999999,
        "page":1,
        "offset":10000,
        "sort":"desc",
        "apikey":API_KEY
    }

    r = requests.get(BASE_URL, params=params)

    return r.json()


def get_internal_transactions(address):

    params = {
        "chainid":1,
        "module":"account",
        "action":"txlistinternal",
        "address":address,
        "startblock":0,
        "endblock":99999999,
        "page":1,
        "offset":10000,
        "sort":"desc",
        "apikey":API_KEY
    }

    r = requests.get(BASE_URL, params=params)

    return r.json()


def get_logs(address):

    params = {
        "chainid":1,
        "module":"logs",
        "action":"getLogs",
        "fromBlock":"0",
        "toBlock":"latest",
        "address":address,
        "apikey":API_KEY
    }

    r = requests.get(BASE_URL, params=params)

    return r.json()