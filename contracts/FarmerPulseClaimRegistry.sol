// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title FarmerPulseClaimRegistry
 * @dev Parametric crop insurance on-chain claim and ZK-proof audit log for FarmerPulse
 */
contract FarmerPulseClaimRegistry {
    address public owner;

    struct ClaimRecord {
        uint256 claimId;
        address submitter;
        string proofData;
        uint256 timestamp;
    }

    // Mapping claimId => ClaimRecord
    mapping(uint256 => ClaimRecord) public claims;

    event ClaimLogged(
        uint256 indexed claimId,
        address indexed submitter,
        string proofData,
        uint256 timestamp
    );

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can perform this action");
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    /**
     * @notice Logs a verified ZK-proof and claim identifier onto the blockchain
     * @param claimId Unique identifier of the claim in FarmerPulse DB
     * @param proofData Serialized Groth16 zk-SNARK proof or IPFS hash of proof payload
     */
    function logClaim(uint256 claimId, string calldata proofData) external {
        require(claimId > 0, "Invalid claim ID");
        require(bytes(proofData).length > 0, "Empty proof data");

        claims[claimId] = ClaimRecord({
            claimId: claimId,
            submitter: msg.sender,
            proofData: proofData,
            timestamp: block.timestamp
        });

        emit ClaimLogged(claimId, msg.sender, proofData, block.timestamp);
    }

    /**
     * @notice Helper to retrieve claim record
     */
    function getClaim(uint256 claimId) external view returns (ClaimRecord memory) {
        require(claims[claimId].timestamp > 0, "Claim not found");
        return claims[claimId];
    }
}
