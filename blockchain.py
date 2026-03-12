import json
import os
import hashlib
import time

BLOCKCHAIN_FILE = "blockchain_data.json"


# ================= CREATE GENESIS BLOCK =================
def create_genesis():
    if not os.path.exists(BLOCKCHAIN_FILE):
        genesis_block = [{
            "index": 0,
            "timestamp": str(time.time()),
            "certificate_hash": "GENESIS",
            "previous_hash": "0",
            "block_hash": "GENESIS_HASH"
        }]

        with open(BLOCKCHAIN_FILE, "w") as f:
            json.dump(genesis_block, f, indent=4)


# ================= LOAD BLOCKCHAIN =================
def load_chain():
    create_genesis()

    with open(BLOCKCHAIN_FILE, "r") as f:
        return json.load(f)


# ================= SAVE BLOCKCHAIN =================
def save_chain(chain):
    with open(BLOCKCHAIN_FILE, "w") as f:
        json.dump(chain, f, indent=4)


# ================= CREATE BLOCK =================
def create_block(cert_hash):

    chain = load_chain()
    last_block = chain[-1]

    new_block = {
        "index": len(chain),
        "timestamp": str(time.time()),
        "certificate_hash": cert_hash,
        "previous_hash": last_block["block_hash"]
    }

    # Generate block hash
    block_string = json.dumps(new_block, sort_keys=True).encode()
    new_block["block_hash"] = hashlib.sha256(block_string).hexdigest()

    chain.append(new_block)
    save_chain(chain)

def rebuild_blockchain_from_db(certificates):

    chain = load_chain()

    existing_hashes = [block["certificate_hash"] for block in chain]

    for cert in certificates:
        if cert.certificate_hash not in existing_hashes:
            create_block(cert.certificate_hash)



# ================= VERIFY BLOCK =================
def verify_block(cert_hash):

    chain = load_chain()

    for block in chain:
        if block["certificate_hash"] == cert_hash:
            return True

    return False
