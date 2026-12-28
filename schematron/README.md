# Schematron for the AEAT SPFE business rules

Unofficial Schematron translation of the AEAT business rules ("validaciones de negocio de la AEAT", stage 5 of the SPFE validation described in `Validaciones_Factura_Electronica.pdf`).
AEAT publishes these rules only as PDF; there is no official Schematron for them.
The EN 16931 rules (stage 4) are not part of these files.

| File | Rules | Document |
|---|---|---|
| [SPFE-AnexoI.sch](SPFE-AnexoI.sch) | Anexo I, UBL 2.5 `Invoice` | [ReglasNegocio_AnexoUno.pdf](../aeat/2026-12-28-documentacion-spfe/ReglasNegocio_AnexoUno.pdf) v0.2 of 2026-12-22 |
| [SPFE-AnexoII.sch](SPFE-AnexoII.sch) | Anexo II, UBL 2.5 `ApplicationResponse` (pago, rechazo, cobro, impago) | [ReglasNegocio_AnexoDos.pdf](../aeat/2026-12-28-documentacion-spfe/ReglasNegocio_AnexoDos.pdf) v0.2 of 2026-12-22 |

Both use `queryBinding="xslt2"`.
The test suite runs with the ph-schematron engine `iso-schematron`; the valid test files also pass with `schxslt2` and `pure-xslt`.
The UBL paths come from Anexo I and II of Orden HAC/1028/2026 and from `bt_invoice.properties` / `bg_invoice.properties`.
Every assertion has the AEAT rule ID as `id` and the rule description of the AEAT document, verbatim in Spanish, as text.
A rule that is checked in several places (line, document level allowance or charge, VAT breakdown) has one assertion per place, all with the same ID.

## Tests

`tests/generate.py` writes one valid base document and one variant per rule to `tests/anexo-i/` and `tests/anexo-ii/`, together with `expected.json`, the exact set of rule IDs each file must fail.
`tests/run.py` validates all files with the ph-schematron CLI and compares the result with `expected.json`.

```
python3 schematron/tests/generate.py
python3 schematron/tests/run.py
```

The CLI jar is the newest released `ph-schematron-cli-*-shaded.jar` in the local Maven repository, or the one named in the environment variable `PH_SCHEMATRON_CLI`.

The AEAT examples fail only rules that are newer than the examples:
`factura.xml` (2026-10-29) fails BR-ES-CO-1 (issue date 2026-10-05, before the Order entered into force), `Pagar.xml` fails BR-PAGO-9 and `Cobrada.xml` fails BR-COBRO-6 (neither has a reception date of the goods or of the invoice).

## Rules not implemented

These rules need data that is not in the document, or the AEAT text does not define what to check.

| Rule | Reason |
|---|---|
| BR-ES-CO-3 | Needs the date of submission to the SPFE |
| BR-ES-CO-20, BR-ES-CO-21, BR-ES-CO-22, BR-ES-CO-24 | Refer to codes "correspondiente a un Impuesto Especial"; list L9 does not say which of its codes are "Impuestos Especiales" (e.g. IEP and IEDE) |
| BR-ES-CO-23 | Allows only IET as tax charge; unclear whether IMPTAS ("Otros impuestos y tasas") and RESTO ("Otros cargos") count as "impuesto" |
| BR-ES-N-6 | States that the taxable amount is set by the issuer; nothing to check |
| BR-ANEXOII-1 to BR-ANEXOII-5 | Need the invoices and messages stored in the SPFE, the sender and the service called |
| BR-PAGO-2, BR-RECHAZO-2, BR-COBRO-2, BR-IMPAGO-2 | Need the date of submission to the SPFE |
| BR-PAGO-5, BR-PAGO-6, BR-PAGO-8, BR-COBRO-5, BR-IMPAGO-5 | Need the invoice type code or the amount due of the invoice stored in the SPFE |

Not implemented either, because they have no rule ID: the sentences on the VAT categories not allowed per qualifier (e.g. "Con el calificador IVA, no podrán utilizarse los códigos ... L ... ni M"), the 8 decimals of BT-ES-7, and the cardinalities of Tabla ES-2 that no BR-ES rule covers (BT-23).

## Interpretations

Where the AEAT text leaves room, the Schematron does the following.
These points are open until AEAT publishes machine-readable rules or answers them.

* Codes of the lists L7, L8 and L10 (`cbc:Name` of `AdditionalItemProperty`, `cbc:ID` of `AdditionalDocumentReference` and `CollectionInvoiceLine`) are recognised both with the qualifier prefix of the Order, as in the AEAT example (`urn:aeat:names:specification:schema:lin:REGI`), and without it (`REGI`).
* A line may have two regime keys.
  Following Tabla ES-5, the rules "categoría X - claves permitidas" (BR-ES-IVA-CR-1 to 9, BR-ES-IGIC-CR-1 to 9, BR-ES-IPSI-CR-1 to 6) require one key of the line to be in the list; the second key is checked only by the rules on compatible keys.
* Rules restricted to a qualifier (IVA, IGIC, IPSI) apply to a line by its own regime key group, and to document level allowances, charges and the VAT breakdown if any line of the invoice has that qualifier.
* Products are compared with a tolerance of 0.01 (BR-ES-CO-11, CO-12, CO-14, CO-16, N-7); the rounding rules of EN 16931 6.5.14 are not reproduced exactly.
* BR-ES-CO-16 for IEE: the charge amount must be the base multiplied by 5.11269632 %, and no rate (BT-143) may be given.
* BR-ES-S-1/S-2, BR-ES-L-1/L-3 and BR-ES-N-3/N-4: the rule for other invoices applies to type codes other than 384 and 471, the rule for corrective invoices to 384 and 471.
* BR-ES-Z-1: a NIF of a natural person is one that starts with a digit or with K, L, M, X, Y or Z.
  The rule is applied to the buyer NIF with qualifier LOC and to VAT numbers starting with "ES" (without the prefix).
* BR-ES-25: the PDF says "3 o 4", list L6 has "03" and "04"; both forms are recognised.
* BR-ES-IVA-CR-15 / IGIC-CR-15: categories D and F are allowed only on lines that also have key 07; document level allowances and charges with D or F are not checked, as they have no regime key.
* BR-ES-IVA-CR-18 / IGIC-CR-18: "otras líneas con una clave distinta de 06" is read as "every line has key 06", as key 06 may be combined with 11, 14 or 15 (BR-ES-IVA-CR-11, BR-ES-N-12).
* BR-ES-N-5: for each VAT rate of the lines with category N and key 01, there must be a VAT breakdown N with that rate and one with the matching recargo rate (21 → 5.2 or 1.75, 10 → 1.4, 4 → 0.5, 5 → 0.62, 2 → 0.26, 7.5 → 1, 0 → 0), both with the same taxable amount.
* BR-ES-N-8 / N-9 at document level: an allowance or charge with category N belongs to the recargo de equivalencia if the invoice has a line with category N and key 01, otherwise to the grupo de entidades (as described before Tabla ES-17).
* BR-ES-D-4 / F-4: the amounts are grouped by exemption reason code only, not by exemption reason text.
* BR-PAGO-9, BR-COBRO-6, BR-IMPAGO-6: "alternativos entre sí, debe informarse uno u otro" is read as exactly one of the two dates.

## Inconsistencies in the AEAT documents

* BR-ES-IPSI-CR-7 allows key 08 together with 11, BR-ES-IPSI-CR-8 allows 11 only together with 20.
  The Schematron implements both literally, so a line with 08 and 11 fails BR-ES-IPSI-CR-8.
  For IVA and IGIC the corresponding rules agree.
* BR-ES-13: the PDF requires the base (BT-ES-6) only if a rate (BT-ES-7) is given.
  `errores_negocio.properties` of 2026-12-23 has two messages that make both base and rate mandatory for codes other than IMPTAS.
  The Schematron follows the PDF.
* BR-ES-IVA-CR-7 to 9 allow only one key for N, D and F, but Tabla ES-5 shows second keys for these categories (e.g. D: 05 with 07 or 09).
  This is why the category rules check only one key (see above).
* The rule numbering of Tabla ES-17 jumps from BR-ES-N-9 to BR-ES-N-12.
