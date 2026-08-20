/**
 * The contract layer — the app's single source of truth for the Astrova data
 * shapes it exchanges with the API.
 *
 * The RESPONSE contract (the report envelope, its section types, and the
 * runtime `validateReport` / `assertValidReport` validator) is owned by
 * @astrova/core and re-exported verbatim here — the app never redeclares it.
 * The REQUEST contract lives in ./requests and mirrors the server's schemas.
 *
 * Import everything contract-related from `@/contract`:
 *   import { AstrovaReport, validateReport, ChartRequest } from '@/contract';
 */
export * from '@astrova/core';
export * from './requests';
