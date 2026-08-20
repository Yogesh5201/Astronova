/**
 * Error types, mirroring the relevant slice of the Python `errors` module.
 *
 * Only the contract error is needed on the TypeScript side: `assertValidReport`
 * throws it when a document does not conform to the frozen envelope. As in
 * Python, this signals an INTERNAL consistency failure — the producer promised a
 * shape it did not deliver. Fix the producer; never loosen the contract.
 */

/** Base for all Astrova errors (mirrors Python `AstrovaEphemerisError`). */
export class AstrovaError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "AstrovaError";
    Object.setPrototypeOf(this, new.target.prototype);
  }
}

/** Raised when a composite report fails its envelope contract
 * (mirrors Python `ReportContractError`). */
export class ReportContractError extends AstrovaError {
  /** The individual, path-tagged violations that caused the failure. */
  readonly violations: readonly string[];

  constructor(message: string, violations: readonly string[] = []) {
    super(message);
    this.name = "ReportContractError";
    this.violations = violations;
    Object.setPrototypeOf(this, new.target.prototype);
  }
}
