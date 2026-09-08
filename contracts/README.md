# FarmerPulse Smart Contracts (Polygon Amoy Testnet)

This directory contains the smart contract `FarmerPulseClaimRegistry.sol` used to immutably anchor parametric crop insurance claims and ZK-proofs on-chain.

---

## 1. Quick Deploy via Remix IDE (Recommended — 2 Minutes)

1. Open [Remix Ethereum IDE](https://remix.ethereum.org/).
2. Create a new file `FarmerPulseClaimRegistry.sol` and paste the contents of `contracts/FarmerPulseClaimRegistry.sol`.
3. In the Solidity Compiler tab, select compiler version `0.8.20` or higher, then click **Compile**.
4. In the Deploy & Run Transactions tab:
   - Environment: Select **Injected Provider - MetaMask**.
   - Ensure your MetaMask is connected to **Polygon Amoy Testnet**:
     - **Network Name**: Polygon Amoy Testnet
     - **RPC URL**: `https://rpc-amoy.polygon.technology/`
     - **Chain ID**: `80002`
     - **Currency Symbol**: `MATIC`
     - **Block Explorer**: `https://amoy.polygonscan.com/`
     - Get free testnet tokens from: [Polygon Faucet](https://faucet.polygon.technology/).
5. Click **Deploy**. Confirm the transaction in MetaMask.
6. Copy the deployed contract address (e.g., `0x1234...abcd`).

---

## 2. Configure Backend

In `backend/.env`, set:

```env
RPC_URL=https://rpc-amoy.polygon.technology/
CONTRACT_ADDRESS=0xYourDeployedContractAddress
PRIVATE_KEY=0xYourWalletPrivateKey
```

When configured, every claim that advances to "On-Chain Log" in FarmerPulse will submit a live EVM transaction to Polygon Amoy, and the frontend will provide a direct clickable link to Polygonscan!

If these variables are omitted or set to placeholder defaults, FarmerPulse automatically falls back to deterministic local mock hashes (`0xmock...`) so the full end-to-end workflow still functions without gas fees.
