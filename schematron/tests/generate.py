#!/usr/bin/env python3
#
# Copyright (C) 2026 Philip Helger (www.helger.com)
# philip[at]helger[dot]com
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#         http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
"""
Generates the test files for SPFE-AnexoI.sch and SPFE-AnexoII.sch.

Every test case is a small variation of a valid base document. The expected result of each
file (the exact set of failed rule IDs) is written to expected.json next to the files.
"""

import json
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))

NS_INV = 'xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"'
NS_AR = 'xmlns="urn:oasis:names:specification:ubl:schema:xsd:ApplicationResponse-2"'
NS_COMMON = ('xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" '
             'xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"')

URN = 'urn:aeat:names:specification:schema:'


def regi(key, qual='IVA'):
    return ('<cac:AdditionalItemProperty><cbc:Name>' + URN + 'lin:REGI</cbc:Name><cbc:Value>' + key +
            '</cbc:Value>' + ('<cbc:ValueQualifier>' + qual + '</cbc:ValueQualifier>' if qual else '') +
            '</cac:AdditionalItemProperty>')


def rcat(ref, situ):
    return ('<cac:AdditionalItemProperty><cbc:Name>' + URN + 'lin:RCAT</cbc:Name><cbc:Value>' + ref +
            '</cbc:Value>' + ('<cbc:ValueQualifier>' + situ + '</cbc:ValueQualifier>' if situ else '') +
            '</cac:AdditionalItemProperty>')


def tax_cat(elem, cat, rate, ex_code=None, ex_reason=None):
    s = '<cac:' + elem + '><cbc:ID>' + cat + '</cbc:ID>'
    if rate is not None:
        s += '<cbc:Percent>' + rate + '</cbc:Percent>'
    if ex_reason:
        s += '<cbc:TaxExemptionReason>' + ex_reason + '</cbc:TaxExemptionReason>'
    if ex_code:
        s += '<cbc:TaxExemptionReasonCode>' + ex_code + '</cbc:TaxExemptionReasonCode>'
    return s + '<cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:' + elem + '>'


def line(cat='S', rate='21', keys=(('01', 'IVA'),), amount='100.00', ex_code=None, ex_reason=None,
         props='', charges='', line_id='1'):
    return ('<cac:InvoiceLine><cbc:ID>' + line_id + '</cbc:ID>'
            '<cbc:InvoicedQuantity unitCode="C62">1</cbc:InvoicedQuantity>'
            '<cbc:LineExtensionAmount currencyID="EUR">' + amount + '</cbc:LineExtensionAmount>' + charges +
            '<cac:Item><cbc:Name>Artículo</cbc:Name>' + tax_cat('ClassifiedTaxCategory', cat, rate, ex_code, ex_reason) +
            ''.join(regi(k, q) for k, q in keys) + props + '</cac:Item>'
            '<cac:Price><cbc:PriceAmount currencyID="EUR">' + amount + '</cbc:PriceAmount></cac:Price>'
            '</cac:InvoiceLine>')


def line_charge(code, amount, base=None, factor=None):
    s = '<cac:AllowanceCharge><cbc:ChargeIndicator>true</cbc:ChargeIndicator><cbc:AllowanceChargeReason>Impuesto</cbc:AllowanceChargeReason>'
    if factor is not None:
        s += '<cbc:MultiplierFactorNumeric>' + factor + '</cbc:MultiplierFactorNumeric>'
    s += '<cbc:Amount currencyID="EUR">' + amount + '</cbc:Amount>'
    if base is not None:
        s += '<cbc:BaseAmount currencyID="EUR">' + base + '</cbc:BaseAmount>'
    s += '<cac:TaxCategory><cbc:ID>S</cbc:ID><cac:TaxScheme>'
    if code:
        s += '<cbc:TaxTypeCode>' + code + '</cbc:TaxTypeCode>'
    return s + '</cac:TaxScheme></cac:TaxCategory></cac:AllowanceCharge>'


def doc_ac(charge, cat, rate, amount='10.00', ex_code=None, tax_detail=''):
    return ('<cac:AllowanceCharge><cbc:ChargeIndicator>' + ('true' if charge else 'false') + '</cbc:ChargeIndicator>'
            '<cbc:AllowanceChargeReason>Motivo</cbc:AllowanceChargeReason>'
            '<cbc:Amount currencyID="EUR">' + amount + '</cbc:Amount>' + tax_cat('TaxCategory', cat, rate, ex_code) +
            tax_detail + '</cac:AllowanceCharge>')


def doc_tax_detail(code, amount=None, base=None, rate=None):
    s = '<cac:TaxTotal><cbc:TaxAmount currencyID="EUR">' + (amount or '0.00') + '</cbc:TaxAmount><cac:TaxSubtotal>'
    if base is not None:
        s += '<cbc:TaxableAmount currencyID="EUR">' + base + '</cbc:TaxableAmount>'
    if amount is not None:
        s += '<cbc:TaxAmount currencyID="EUR">' + amount + '</cbc:TaxAmount>'
    s += '<cac:TaxCategory>'
    if rate is not None:
        s += '<cbc:Percent>' + rate + '</cbc:Percent>'
    return s + '<cac:TaxScheme><cbc:TaxTypeCode>' + code + '</cbc:TaxTypeCode></cac:TaxScheme></cac:TaxCategory></cac:TaxSubtotal></cac:TaxTotal>'


def subtotal(cat, rate, base='100.00', amount='21.00', ex_code=None):
    s = ('<cac:TaxSubtotal><cbc:TaxableAmount currencyID="EUR">' + base + '</cbc:TaxableAmount>'
         '<cbc:TaxAmount currencyID="EUR">' + amount + '</cbc:TaxAmount>')
    return s + tax_cat('TaxCategory', cat, rate, ex_code) + '</cac:TaxSubtotal>'


def coll(code, amount='10.00', desc='Concepto', subtotals=''):
    s = '<cac:CollectionInvoiceLine><cbc:ID>' + URN + 'add:' + code + '</cbc:ID>'
    s += '<cbc:TaxInclusiveLineExtensionAmount currencyID="EUR">' + amount + '</cbc:TaxInclusiveLineExtensionAmount>'
    if subtotals:
        s += '<cac:TaxTotal><cbc:TaxAmount currencyID="EUR">' + amount + '</cbc:TaxAmount>' + subtotals + '</cac:TaxTotal>'
    s += '<cac:Item>' + ('<cbc:Description>' + desc + '</cbc:Description>' if desc else '') + '<cbc:Name>' + code + '</cbc:Name></cac:Item>'
    return s + '</cac:CollectionInvoiceLine>'


def coll_sub(amount, base=None, rate=None):
    s = '<cac:TaxSubtotal>'
    if base is not None:
        s += '<cbc:TaxableAmount currencyID="EUR">' + base + '</cbc:TaxableAmount>'
    if amount is not None:
        s += '<cbc:TaxAmount currencyID="EUR">' + amount + '</cbc:TaxAmount>'
    s += '<cac:TaxCategory><cbc:ID>S</cbc:ID>'
    if rate is not None:
        s += '<cbc:Percent>' + rate + '</cbc:Percent>'
    return s + '<cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:TaxCategory></cac:TaxSubtotal>'


def wth(total, subs):
    return '<cac:WithholdingTaxTotal><cbc:TaxAmount currencyID="EUR">' + total + '</cbc:TaxAmount>' + subs + '</cac:WithholdingTaxTotal>'


def wth_sub(base, rate, amount, concept='01'):
    s = ('<cac:TaxSubtotal><cbc:TaxableAmount currencyID="EUR">' + base + '</cbc:TaxableAmount>'
         '<cbc:TaxAmount currencyID="EUR">' + amount + '</cbc:TaxAmount><cac:TaxCategory><cbc:ID>S</cbc:ID>'
         '<cbc:Percent>' + rate + '</cbc:Percent><cac:TaxScheme><cbc:ID>WTH</cbc:ID>')
    if concept:
        s += '<cbc:TaxTypeCode>' + concept + '</cbc:TaxTypeCode>'
    return s + '</cac:TaxScheme></cac:TaxCategory></cac:TaxSubtotal>'


def docref(code, uuid=None, type_code=None, desc=None):
    s = '<cac:AdditionalDocumentReference><cbc:ID>' + URN + code + '</cbc:ID>'
    if uuid:
        s += '<cbc:UUID>' + uuid + '</cbc:UUID>'
    if type_code:
        s += '<cbc:DocumentTypeCode>' + type_code + '</cbc:DocumentTypeCode>'
    if desc:
        s += '<cbc:DocumentDescription>' + desc + '</cbc:DocumentDescription>'
    return s + '</cac:AdditionalDocumentReference>'


QR = docref('QR', uuid='https://prewww2.aeat.es/wlpl/TIKE-CONT/ValidarQR?nif=B12345674&amp;numserie=A-2026/0001', desc='VERIFACTU')


def address(street=True, city=True, zone=True, sub=True, country='ES'):
    return ('<cac:PostalAddress>' + ('<cbc:StreetName>Calle Mayor 1</cbc:StreetName>' if street else '') +
            ('<cbc:CityName>Madrid</cbc:CityName>' if city else '') +
            ('<cbc:PostalZone>28001</cbc:PostalZone>' if zone else '') +
            ('<cbc:CountrySubentity>Madrid</cbc:CountrySubentity>' if sub else '') +
            '<cac:Country><cbc:IdentificationCode>' + country + '</cbc:IdentificationCode></cac:Country></cac:PostalAddress>')


def party(nif, address_xml, legal_id=None, scheme='LOC'):
    scheme_attr = ' schemeID="FC"' if scheme == 'LOC' else ''
    return ('<cac:Party>' + address_xml + '<cac:PartyTaxScheme><cbc:CompanyID' + scheme_attr + '>' + nif +
            '</cbc:CompanyID><cac:TaxScheme><cbc:ID>' + scheme + '</cbc:ID></cac:TaxScheme></cac:PartyTaxScheme>'
            '<cac:PartyLegalEntity><cbc:RegistrationName>Empresa</cbc:RegistrationName>' +
            ('<cbc:CompanyID>' + (legal_id or nif) + '</cbc:CompanyID>' if scheme == 'LOC' else '') +
            '</cac:PartyLegalEntity></cac:Party>')


def invoice(inv_id='A-2026/0001', issue='2026-11-15', due='2026-12-15', type_code='380', tax_point=None,
            period='', billing='', docrefs=QR, supplier=None, customer=None, prepaid='', doc_acs='',
            tax_total=None, withholding='', rounding=None, colls='', lines=None):
    if supplier is None:
        supplier = party('B12345674', address())
    if customer is None:
        customer = party('Q2826000H', address())
    if tax_total is None:
        tax_total = '<cac:TaxTotal><cbc:TaxAmount currencyID="EUR">21.00</cbc:TaxAmount>' + subtotal('S', '21') + '</cac:TaxTotal>'
    if lines is None:
        lines = line()
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<Invoice ' + NS_INV + ' ' + NS_COMMON + '>'
            '<cbc:CustomizationID>urn:cen.eu:en16931:2026#conformant#urn:aeat.es:spfe:1.0.0:extended</cbc:CustomizationID>'
            '<cbc:ProfileID>urn:aeat:names:specification:ubl:schema:profile:B2B</cbc:ProfileID>'
            '<cbc:ID>' + inv_id + '</cbc:ID><cbc:IssueDate>' + issue + '</cbc:IssueDate>' +
            ('<cbc:DueDate>' + due + '</cbc:DueDate>' if due else '') +
            '<cbc:InvoiceTypeCode>' + type_code + '</cbc:InvoiceTypeCode>' +
            ('<cbc:TaxPointDate>' + tax_point + '</cbc:TaxPointDate>' if tax_point else '') +
            '<cbc:DocumentCurrencyCode>EUR</cbc:DocumentCurrencyCode>' + period + billing + docrefs +
            '<cac:AccountingSupplierParty>' + supplier + '</cac:AccountingSupplierParty>'
            '<cac:AccountingCustomerParty>' + customer + '</cac:AccountingCustomerParty>' + prepaid + doc_acs +
            tax_total + withholding +
            '<cac:LegalMonetaryTotal><cbc:LineExtensionAmount currencyID="EUR">100.00</cbc:LineExtensionAmount>'
            '<cbc:TaxExclusiveAmount currencyID="EUR">100.00</cbc:TaxExclusiveAmount>'
            '<cbc:TaxInclusiveAmount currencyID="EUR">121.00</cbc:TaxInclusiveAmount>' +
            ('<cbc:PayableRoundingAmount currencyID="EUR">' + rounding + '</cbc:PayableRoundingAmount>' if rounding else '') +
            '<cbc:PayableAmount currencyID="EUR">121.00</cbc:PayableAmount></cac:LegalMonetaryTotal>' +
            colls + lines + '</Invoice>\n')


def tt(*subs, amount='21.00'):
    return '<cac:TaxTotal><cbc:TaxAmount currencyID="EUR">' + amount + '</cbc:TaxAmount>' + ''.join(subs) + '</cac:TaxTotal>'


def period(start, end):
    return ('<cac:InvoicePeriod>' + ('<cbc:StartDate>' + start + '</cbc:StartDate>' if start else '') +
            ('<cbc:EndDate>' + end + '</cbc:EndDate>' if end else '') + '</cac:InvoicePeriod>')


def prepaid(date):
    return '<cac:PrepaidPayment><cbc:PaidAmount currencyID="EUR">121.00</cbc:PaidAmount><cbc:PaidDate>' + date + '</cbc:PaidDate></cac:PrepaidPayment>'


def billing(inv_id='A-2026/0000', date='2026-11-01'):
    return ('<cac:BillingReference><cac:InvoiceDocumentReference>' + ('<cbc:ID>' + inv_id + '</cbc:ID>' if inv_id else '') +
            ('<cbc:IssueDate>' + date + '</cbc:IssueDate>' if date else '') + '</cac:InvoiceDocumentReference></cac:BillingReference>')


IEDMT_OK = coll('IEDMT', '4.75', subtotals=coll_sub('4.75', '100.00', '4.75'))
WTH_OK = wth('15.00', wth_sub('100.00', '15', '15.00'))
N01_SUBS = tt(subtotal('N', '21', '100.00', '21.00'), subtotal('N', '5.2', '100.00', '5.20'), amount='26.20')
N06_SUBS = tt(subtotal('N', '21', '100.00', '21.00'))
D_SUBS = tt(subtotal('D', '0', '100.00', '0.00'), amount='0.00')
F_SUBS = tt(subtotal('F', '0', '100.00', '0.00'), amount='0.00')

# name -> (document, set of rule IDs expected to fail)
CASES_I = {
    # Valid documents
    'valid-base': (invoice(), []),
    'valid-period': (invoice(period=period('2026-11-01', '2026-11-10'), tax_point='2026-11-05'), []),
    'valid-billing-reference': (invoice(billing=billing()), []),
    'valid-prepaid': (invoice(prepaid=prepaid('2026-11-10')), []),
    'valid-supl-mino': (invoice(colls=coll('SUPL') + coll('MINO')), []),
    'valid-iedmt-otros': (invoice(colls=IEDMT_OK + coll('OTROS', '3.00', subtotals=coll_sub('3.00'))), []),
    'valid-retention': (invoice(colls=coll('RETE', '15.00'), withholding=WTH_OK), []),
    'valid-line-charges': (invoice(lines=line(charges=line_charge('IEH', '5.00', '100.00', '5') + line_charge('IEE', '5.11', '100.00')
                                              + line_charge('IMPTAS', '1.00')))
                           , []),
    'valid-doc-charge-taxes': (invoice(doc_acs=doc_ac(True, 'S', '21', tax_detail=doc_tax_detail('IEH', '5.00', '100.00', '5'))
                                       + doc_ac(True, 'S', '21', tax_detail=doc_tax_detail('IMPTAS', '1.00'))), []),
    'valid-cadastre': (invoice(lines=line(keys=(('11', 'IVA'),), props=rcat('1234567AB1234C0001DE', '01'))
                               + line(props=rcat('-', '03'), line_id='2')), []),
    'valid-rectificativa': (invoice(type_code='384', billing=billing(),
                                    docrefs=QR + docref('RECT:TIPO', type_code='R1') + docref('RECT:MODALIDAD', type_code='S')
                                    + docref('RECT:IMPORTES', type_code='Base', desc='100.00') + docref('RECT:IMPORTES', type_code='Cuota', desc='21.00'),
                                    lines=line(rate='7.5')), []),
    'valid-authorisation': (invoice(docrefs=QR + docref('AUT', uuid='AUT-2026-1')), []),
    'valid-two-keys': (invoice(lines=line(keys=(('07', 'IVA'), ('11', 'IVA')))), []),
    'valid-key-15': (invoice(tax_point='2026-12-01', lines=line(keys=(('15', 'IVA'),))), []),
    'valid-key-14-public-buyer': (invoice(tax_point='2026-12-01', lines=line(keys=(('14', 'IVA'),))), []),
    'valid-igic': (invoice(lines=line(cat='L', rate='7', keys=(('01', 'IGIC'),)), tax_total=tt(subtotal('L', '7', '100.00', '7.00'), amount='7.00')), []),
    'valid-ipsi': (invoice(lines=line(cat='M', rate='4', keys=(('01', 'IPSI'),)), tax_total=tt(subtotal('M', '4', '100.00', '4.00'), amount='4.00')), []),
    'valid-zero-rate': (invoice(lines=line(cat='Z', rate='0'), tax_total=tt(subtotal('Z', '0', '100.00', '0.00'), amount='0.00')), []),
    'valid-exempt': (invoice(lines=line(cat='E', rate='0', ex_code='VATEX-EU-132'),
                             tax_total=tt(subtotal('E', '0', '100.00', '0.00', 'VATEX-EU-132'), amount='0.00')), []),
    'valid-recargo-equivalencia': (invoice(lines=line(cat='N', rate='21'), tax_total=N01_SUBS), []),
    'valid-grupo-entidades': (invoice(lines=line(cat='N', rate='21', keys=(('06', 'IVA'),)), tax_total=N06_SUBS), []),
    'valid-agencia-viajes': (invoice(lines=line(cat='D', rate='0', keys=(('05', 'IVA'),)), tax_total=D_SUBS), []),
    'valid-bienes-usados': (invoice(lines=line(cat='F', rate='0', keys=(('03', 'IVA'), ('07', 'IVA')), ex_code='VATEX-EU-F'),
                                    tax_total=tt(subtotal('F', '0', '100.00', '0.00', 'VATEX-EU-F'), amount='0.00')), []),
    'valid-rounding': (invoice(rounding='0.01'), []),

    # 2.1 Límites de integridad
    'BR-ES-1': (invoice(prepaid=prepaid('2026-11-10') + prepaid('2026-11-11')), ['BR-ES-1']),
    'BR-ES-2': (invoice(period=period('2026-11-01', None)), ['BR-ES-2']),
    'BR-ES-3': (invoice(period=period('2026-10-20', '2026-11-05')), ['BR-ES-3']),
    'BR-ES-4': (invoice(period=period('2026-11-10', '2026-11-10')), ['BR-ES-4']),
    'BR-ES-5': (invoice(period=period('2026-11-01', '2026-11-20')), ['BR-ES-5']),
    'BR-ES-6': (invoice(period=period('2026-11-01', '2026-11-10'), tax_point='2026-11-12'), ['BR-ES-6']),
    'BR-ES-7': (invoice(billing=billing(date=None)), ['BR-ES-7']),
    'BR-ES-8': (invoice(supplier=party('B12345674', address(street=False))), ['BR-ES-8']),
    'BR-ES-9': (invoice(supplier=party('B12345674', address(city=False))), ['BR-ES-9']),
    'BR-ES-9-foreign': (invoice(supplier=party('B12345674', address(city=False, country='FR'))), []),
    'BR-ES-10': (invoice(customer=party('Q2826000H', address(street=False))), ['BR-ES-10']),
    'BR-ES-11': (invoice(customer=party('Q2826000H', address(zone=False))), ['BR-ES-11']),
    'BR-ES-12': (invoice(doc_acs=doc_ac(True, 'S', '21', tax_detail=doc_tax_detail('IMPTAS', None))), ['BR-ES-12']),
    'BR-ES-13': (invoice(doc_acs=doc_ac(True, 'S', '21', tax_detail=doc_tax_detail('IEH', '1.00', None, '5'))), ['BR-ES-13']),
    'BR-ES-14': (invoice(tax_total=''), ['BR-ES-14']),
    'BR-ES-15': (invoice(tax_total=tt(subtotal('S', None))), ['BR-ES-15']),
    'BR-ES-16': (invoice(colls=coll('SUPL', desc=None)), ['BR-ES-16']),
    'BR-ES-17': (invoice(colls=IEDMT_OK + IEDMT_OK), ['BR-ES-17']),
    'BR-ES-18': (invoice(colls=coll('OTROS')), ['BR-ES-18']),
    'BR-ES-19': (invoice(colls=coll('IEDMT', '4.75', subtotals=coll_sub('4.75', '100.00', None))), ['BR-ES-19']),
    'BR-ES-20': (invoice(colls=coll('OTROS', '3.00', subtotals=coll_sub(None))), ['BR-ES-20', 'BR-ES-CO-13']),
    'BR-ES-21': (invoice(colls=coll('RETE', '15.00')), ['BR-ES-21']),
    'BR-ES-22': (invoice(colls=coll('RETE', '15.00'), withholding=wth('15.00', wth_sub('100.00', '15', '15.00', None))), ['BR-ES-22']),
    'BR-ES-23': (invoice(lines=line(charges=line_charge(None, '1.00'))), ['BR-ES-23']),
    'BR-ES-24': (invoice(lines=line(props=rcat('1234567AB1234C0001DE', None))), ['BR-ES-24']),
    'BR-ES-25': (invoice(lines=line(props=rcat('1234567AB1234C0001DE', '04'))), ['BR-ES-25']),
    'BR-ES-26': (invoice(lines=line(keys=(('01', None),))), ['BR-ES-26']),
    'BR-ES-27': (invoice(docrefs=docref('QR')), ['BR-ES-27']),
    'BR-ES-28': (invoice(docrefs=QR + docref('AUT')), ['BR-ES-28']),
    'BR-ES-29': (invoice(docrefs=QR + docref('RECT:TIPO')), ['BR-ES-29']),
    'BR-ES-30': (invoice(docrefs=QR + docref('RECT:MODALIDAD')), ['BR-ES-30']),
    'BR-ES-31': (invoice(docrefs=QR + docref('RECT:IMPORTES', type_code='Base')), ['BR-ES-31']),
    'BR-ES-32-length': (invoice(inv_id='A' * 61), ['BR-ES-32']),
    'BR-ES-32-length-trimmed': (invoice(inv_id='  ' + 'A' * 60 + '  '), []),
    'BR-ES-32-chars': (invoice(inv_id='AÑO-2026/1'), ['BR-ES-32']),

    # 2.2 Condiciones
    'BR-ES-CO-1': (invoice(issue='2026-10-05'), ['BR-ES-CO-1']),
    'BR-ES-CO-2': (invoice(tax_point='2026-11-20'), ['BR-ES-CO-2']),
    'BR-ES-CO-4': (invoice(prepaid=prepaid('2026-11-20')), ['BR-ES-CO-4']),
    'BR-ES-CO-5': (invoice(tax_point='2026-11-10', prepaid=prepaid('2026-11-05')), ['BR-ES-CO-5']),
    'BR-ES-CO-6': (invoice(tax_point='2026-11-10', due='2026-11-05'), ['BR-ES-CO-6']),
    'BR-ES-CO-7': (invoice(docrefs=QR + docref('RECT:MODALIDAD', type_code='I') + docref('RECT:IMPORTES', type_code='Base', desc='1.00')), ['BR-ES-CO-7']),
    'BR-ES-CO-8': (invoice(docrefs=QR + docref('RECT:MODALIDAD', type_code='S') + docref('RECT:IMPORTES', type_code='Base', desc='1.00')
                           + docref('RECT:IMPORTES', type_code='Base', desc='2.00')), ['BR-ES-CO-8']),
    'BR-ES-CO-9': (invoice(billing=billing(date='2026-11-20')), ['BR-ES-CO-9']),
    'BR-ES-CO-10': (invoice(supplier=party('B12345674', address(), legal_id='A00000000')), ['BR-ES-CO-10']),
    'BR-ES-CO-11': (invoice(doc_acs=doc_ac(True, 'S', '21', tax_detail=doc_tax_detail('IEH', '6.00', '100.00', '5'))), ['BR-ES-CO-11']),
    'BR-ES-CO-12': (invoice(colls=coll('IEDMT', '5.75', subtotals=coll_sub('5.75', '100.00', '4.75'))), ['BR-ES-CO-12']),
    'BR-ES-CO-13': (invoice(colls=coll('OTROS', '3.00', subtotals=coll_sub('2.00'))), ['BR-ES-CO-13']),
    'BR-ES-CO-14': (invoice(colls=coll('RETE', '14.00'), withholding=wth('14.00', wth_sub('100.00', '15', '14.00'))), ['BR-ES-CO-14']),
    'BR-ES-CO-15-sum': (invoice(colls=coll('RETE', '15.00'), withholding=wth('15.00', wth_sub('50.00', '15', '7.50') + wth_sub('50.00', '15', '7.50') + wth_sub('10.00', '10', '1.00'))), ['BR-ES-CO-15']),
    'BR-ES-CO-15-bt179': (invoice(colls=coll('RETE', '16.00'), withholding=WTH_OK), ['BR-ES-CO-15']),
    'BR-ES-CO-16': (invoice(lines=line(charges=line_charge('IEH', '6.00', '100.00', '5'))), ['BR-ES-CO-16']),
    'BR-ES-CO-16-iee-amount': (invoice(lines=line(charges=line_charge('IEE', '6.00', '100.00'))), ['BR-ES-CO-16']),
    'BR-ES-CO-16-iee-rate': (invoice(lines=line(charges=line_charge('IEE', '5.11', '100.00', '5.11269632'))), ['BR-ES-CO-16']),
    'BR-ES-CO-17': (invoice(lines=line(cat='G', rate='0', keys=(('02', 'IVA'),), props=rcat('1234567AB1234C0001DE', '01'))), ['BR-ES-CO-17']),
    'BR-ES-CO-18': (invoice(colls=IEDMT_OK, lines=line(cat='Z', rate='0')), ['BR-ES-CO-18']),
    'BR-ES-CO-19': (invoice(colls=IEDMT_OK, lines=line(keys=(('09', 'IVA'),))), ['BR-ES-CO-19']),
    'BR-ES-CO-25': (invoice(rounding='0.02'), ['BR-ES-CO-25']),

    # 2.3 Claves de régimen
    'BR-ES-IVA-CR-1': (invoice(lines=line(keys=(('02', 'IVA'),))), ['BR-ES-IVA-CR-1']),
    'BR-ES-IVA-CR-2': (invoice(lines=line(cat='Z', rate='0', keys=(('04', 'IVA'),))), ['BR-ES-IVA-CR-2']),
    'BR-ES-IVA-CR-3': (invoice(lines=line(cat='E', rate='0', keys=(('05', 'IVA'),))), ['BR-ES-IVA-CR-3']),
    'BR-ES-IVA-CR-4': (invoice(lines=line(cat='AE', rate='0', keys=(('07', 'IVA'),))), ['BR-ES-IVA-CR-4']),
    'BR-ES-IVA-CR-5': (invoice(lines=line(cat='O', rate=None, keys=(('02', 'IVA'),))), ['BR-ES-IVA-CR-5']),
    'BR-ES-IVA-CR-6': (invoice(lines=line(cat='G', rate='0', keys=(('01', 'IVA'),))), ['BR-ES-IVA-CR-6']),
    'BR-ES-IVA-CR-7': (invoice(lines=line(cat='N', rate='21', keys=(('09', 'IVA'),)), tax_total=N06_SUBS), ['BR-ES-IVA-CR-7']),
    'BR-ES-IVA-CR-8': (invoice(lines=line(cat='D', rate='0', keys=(('03', 'IVA'),)), tax_total=D_SUBS), ['BR-ES-IVA-CR-8']),
    'BR-ES-IVA-CR-9': (invoice(lines=line(cat='F', rate='0', keys=(('05', 'IVA'),)), tax_total=F_SUBS), ['BR-ES-IVA-CR-9']),
    'BR-ES-IVA-CR-10': (invoice(lines=line(cat='D', rate='0', keys=(('05', 'IVA'), ('11', 'IVA'))), tax_total=D_SUBS), ['BR-ES-IVA-CR-10', 'BR-ES-IVA-CR-14']),
    'BR-ES-IVA-CR-11': (invoice(lines=line(cat='N', rate='21', keys=(('06', 'IVA'), ('08', 'IVA'))), tax_total=N06_SUBS), ['BR-ES-IVA-CR-11', 'BR-ES-IVA-CR-13']),
    'BR-ES-IVA-CR-12': (invoice(lines=line(keys=(('07', 'IVA'), ('09', 'IVA')))), ['BR-ES-IVA-CR-12']),
    'BR-ES-IVA-CR-13': (invoice(lines=line(cat='O', rate=None, keys=(('08', 'IVA'), ('01', 'IVA')))), ['BR-ES-IVA-CR-13']),
    'BR-ES-IVA-CR-14': (invoice(lines=line(keys=(('11', 'IVA'), ('01', 'IVA')))), ['BR-ES-IVA-CR-14']),
    'BR-ES-IVA-CR-15': (invoice(lines=line(keys=(('07', 'IVA'),)), doc_acs=doc_ac(False, 'N', '21'), tax_total=tt(subtotal('S', '21'), subtotal('N', '21', '-10.00', '-2.10'))), ['BR-ES-IVA-CR-15']),
    'BR-ES-IVA-CR-16': (invoice(lines=line(keys=(('07', 'IVA'),)) + line(keys=(('09', 'IVA'),), line_id='2')), ['BR-ES-IVA-CR-16']),
    'BR-ES-IVA-CR-17': (invoice(lines=line(cat='N', rate='21') + line(line_id='2'),
                                tax_total=tt(subtotal('N', '21', '100.00', '21.00'), subtotal('N', '5.2', '100.00', '5.20'), subtotal('S', '21'))), ['BR-ES-IVA-CR-17']),
    'BR-ES-IVA-CR-18': (invoice(lines=line(cat='N', rate='21', keys=(('06', 'IVA'),)) + line(line_id='2'),
                                tax_total=tt(subtotal('N', '21'), subtotal('S', '21'))), ['BR-ES-IVA-CR-18']),
    'BR-ES-IVA-CR-19': (invoice(lines=line(keys=(('15', 'IVA'),))), ['BR-ES-IVA-CR-19']),
    'BR-ES-IVA-CR-20': (invoice(type_code='388', tax_point='2026-12-01', lines=line(keys=(('14', 'IVA'),))), ['BR-ES-IVA-CR-20']),
    'BR-ES-IVA-CR-21': (invoice(period=period('2026-11-01', '2026-11-10'), tax_point='2026-12-01', lines=line(keys=(('15', 'IVA'),))), ['BR-ES-IVA-CR-21', 'BR-ES-6']),
    'BR-ES-IVA-CR-22': (invoice(tax_point='2028-01-01', due='2028-02-01', lines=line(keys=(('15', 'IVA'),))), ['BR-ES-IVA-CR-22']),
    'BR-ES-IVA-CR-23': (invoice(lines=line(cat='F', rate='0', keys=(('03', 'IVA'), ('01', 'IVA'))), tax_total=F_SUBS), ['BR-ES-IVA-CR-23']),
    'BR-ES-IGIC-CR-1': (invoice(lines=line(cat='L', rate='7', keys=(('02', 'IGIC'),)), tax_total=tt(subtotal('L', '7', '100.00', '7.00'))), ['BR-ES-IGIC-CR-1']),
    'BR-ES-IGIC-CR-3': (invoice(lines=line(cat='E', rate='0', keys=(('20', 'IGIC'),))), ['BR-ES-IGIC-CR-3']),
    'BR-ES-IGIC-CR-3-valid-17': (invoice(lines=line(cat='E', rate='0', keys=(('17', 'IGIC'),))), []),
    'BR-ES-IGIC-CR-19': (invoice(lines=line(cat='L', rate='7', keys=(('14', 'IGIC'),)), tax_total=tt(subtotal('L', '7', '100.00', '7.00'))), ['BR-ES-IGIC-CR-19']),
    'BR-ES-IPSI-CR-1': (invoice(lines=line(cat='M', rate='4', keys=(('07', 'IPSI'),)), tax_total=tt(subtotal('M', '4', '100.00', '4.00'))), ['BR-ES-IPSI-CR-1']),
    'BR-ES-IPSI-CR-3': (invoice(lines=line(cat='E', rate='0', keys=(('01', 'IPSI'),))), ['BR-ES-IPSI-CR-3']),
    # 08 + 11 is allowed by BR-ES-IPSI-CR-7 but not by BR-ES-IPSI-CR-8 (inconsistency in the AEAT document)
    'BR-ES-IPSI-CR-8': (invoice(lines=line(cat='M', rate='4', keys=(('11', 'IPSI'), ('08', 'IPSI'))), tax_total=tt(subtotal('M', '4', '100.00', '4.00'))), ['BR-ES-IPSI-CR-8']),

    # 2.4 Categorías de IVA
    'BR-ES-S-1': (invoice(lines=line(rate='7')), ['BR-ES-S-1']),
    'BR-ES-S-1-allowance': (invoice(doc_acs=doc_ac(False, 'S', '16')), ['BR-ES-S-1']),
    'BR-ES-S-2': (invoice(type_code='384', lines=line(rate='9')), ['BR-ES-S-2']),
    'BR-ES-S-3': (invoice(lines=line(rate='10', keys=(('11', 'IVA'),))), ['BR-ES-S-3']),
    'BR-ES-S-4': (invoice(tax_point='2026-12-01', customer=party('B76543210', address()), lines=line(keys=(('14', 'IVA'),))), ['BR-ES-S-4']),
    'BR-ES-S-4-vat': (invoice(tax_point='2026-12-01', customer=party('ESQ2826000H', address(), scheme='VAT'), lines=line(keys=(('14', 'IVA'),))), []),
    'BR-ES-S-5': (invoice(lines=line(ex_code='VATEX-EU-132')), ['BR-ES-S-5']),
    'BR-ES-Z-1': (invoice(customer=party('B76543210', address()), lines=line(cat='Z', rate='0'),
                          tax_total=tt(subtotal('Z', '0', '100.00', '0.00'), amount='0.00')), ['BR-ES-Z-1']),
    'BR-ES-Z-1-natural-person': (invoice(customer=party('12345678Z', address()), lines=line(cat='Z', rate='0'),
                                         tax_total=tt(subtotal('Z', '0', '100.00', '0.00'), amount='0.00')), ['BR-ES-Z-1']),
    'BR-ES-Z-1-388': (invoice(type_code='388', customer=party('12345678Z', address()), lines=line(cat='Z', rate='0'),
                              tax_total=tt(subtotal('Z', '0', '100.00', '0.00'), amount='0.00')), []),
    'BR-ES-Z-2': (invoice(lines=line(cat='Z', rate='0', ex_reason='Motivo'), tax_total=tt(subtotal('Z', '0', '100.00', '0.00'), amount='0.00')), ['BR-ES-Z-2']),
    'BR-ES-Z-3': (invoice(lines=line(cat='Z', rate='0', keys=(('01', 'IGIC'),), ex_reason='Motivo'), tax_total=tt(subtotal('Z', '0', '100.00', '0.00'), amount='0.00')), ['BR-ES-Z-3']),
    'BR-ES-E-1': (invoice(lines=line(cat='E', rate='0', ex_code='VATEX-EU-G')), ['BR-ES-E-1']),
    'BR-ES-E-1-es': (invoice(lines=line(cat='E', rate='0', ex_code='VATEX-ES-IGIC11')), ['BR-ES-E-1']),
    'BR-ES-E-2': (invoice(lines=line(cat='E', rate='0', keys=(('04', 'IVA'),), ex_code='VATEX-EU-132')), ['BR-ES-E-2']),
    'BR-ES-E-3': (invoice(lines=line(cat='E', rate='0', keys=(('01', 'IGIC'),), ex_code='VATEX-ES-IPSI7')), ['BR-ES-E-3']),
    'BR-ES-E-4': (invoice(lines=line(cat='E', rate='0', keys=(('19', 'IPSI'),), ex_code='VATEX-ES-IGIC11')), ['BR-ES-E-4']),
    'BR-ES-E-5': (invoice(tax_total=tt(subtotal('S', '21'), subtotal('E', '5', '0.00', '0.00'))), ['BR-ES-E-5']),
    'BR-ES-AE-1': (invoice(tax_total=tt(subtotal('S', '21'), subtotal('AE', '21', '0.00', '0.00'))), ['BR-ES-AE-1']),
    'BR-ES-O-1': (invoice(lines=line(cat='O', rate=None, ex_code='VATEX-EU-132')), ['BR-ES-O-1']),
    'BR-ES-G-1': (invoice(tax_total=tt(subtotal('S', '21'), subtotal('G', '21', '0.00', '0.00'))), ['BR-ES-G-1']),
    'BR-ES-L-1': (invoice(lines=line(cat='L', rate='21', keys=(('01', 'IGIC'),)), tax_total=tt(subtotal('L', '21'))), ['BR-ES-L-1']),
    'BR-ES-L-2': (invoice(lines=line(cat='L', rate='7', keys=(('01', 'IGIC'),), ex_reason='Motivo'), tax_total=tt(subtotal('L', '7', '100.00', '7.00'))), ['BR-ES-L-2']),
    'BR-ES-L-3': (invoice(type_code='384', lines=line(cat='L', rate='21', keys=(('01', 'IGIC'),)), tax_total=tt(subtotal('L', '21'))), ['BR-ES-L-3']),
    'BR-ES-L-3-valid': (invoice(type_code='384', lines=line(cat='L', rate='13.5', keys=(('01', 'IGIC'),)), tax_total=tt(subtotal('L', '13.5', '100.00', '13.50'))), []),
    'BR-ES-M-1': (invoice(lines=line(cat='M', rate='21', keys=(('01', 'IPSI'),)), tax_total=tt(subtotal('M', '21'))), ['BR-ES-M-1']),
    'BR-ES-M-2': (invoice(lines=line(cat='M', rate='4', keys=(('01', 'IPSI'),), ex_code='VATEX-ES-IPSI7'), tax_total=tt(subtotal('M', '4', '100.00', '4.00'))), ['BR-ES-M-2']),
    'BR-ES-N-1': (invoice(doc_acs=doc_ac(True, 'N', '21')), ['BR-ES-N-1']),
    'BR-ES-N-2': (invoice(lines=line(cat='N', rate='21'), tax_total=N06_SUBS), ['BR-ES-N-2', 'BR-ES-N-5']),
    'BR-ES-N-3': (invoice(lines=line(cat='N', rate='7', keys=(('06', 'IVA'),)), tax_total=tt(subtotal('N', '7', '100.00', '7.00'))), ['BR-ES-N-3']),
    'BR-ES-N-4': (invoice(type_code='384', lines=line(cat='N', rate='7', keys=(('06', 'IVA'),)), tax_total=tt(subtotal('N', '7', '100.00', '7.00'))), ['BR-ES-N-4']),
    'BR-ES-N-5': (invoice(lines=line(cat='N', rate='21'), tax_total=tt(subtotal('N', '21', '100.00', '21.00'), subtotal('N', '5.2', '90.00', '4.68'))), ['BR-ES-N-5']),
    'BR-ES-N-5-1.75': (invoice(lines=line(cat='N', rate='21'), tax_total=tt(subtotal('N', '21', '100.00', '21.00'), subtotal('N', '1.75', '100.00', '1.75'))), []),
    'BR-ES-N-7': (invoice(lines=line(cat='N', rate='21', keys=(('06', 'IVA'),)), tax_total=tt(subtotal('N', '21', '100.00', '20.00'))), ['BR-ES-N-7']),
    'BR-ES-N-8': (invoice(lines=line(cat='N', rate='21', ex_code='VATEX-EU-132'), tax_total=N01_SUBS), ['BR-ES-N-8']),
    'BR-ES-N-9': (invoice(lines=line(cat='N', rate='21', keys=(('06', 'IVA'),), ex_code='VATEX-EU-132'), tax_total=N06_SUBS), ['BR-ES-N-9']),
    'BR-ES-N-12': (invoice(lines=line(cat='N', rate='10', keys=(('06', 'IVA'), ('11', 'IVA'))), tax_total=tt(subtotal('N', '10', '100.00', '10.00'))), ['BR-ES-N-12']),
    'BR-ES-D-1': (invoice(lines=line(cat='D', rate='0', keys=(('05', 'IVA'),))), ['BR-ES-D-1']),
    'BR-ES-D-2': (invoice(lines=line(cat='D', rate='21', keys=(('05', 'IVA'),)), tax_total=D_SUBS), ['BR-ES-D-2']),
    'BR-ES-D-3': (invoice(lines=line(cat='D', rate='0', keys=(('05', 'IVA'),)), doc_acs=doc_ac(True, 'D', '21'),
                          tax_total=tt(subtotal('D', '0', '110.00', '0.00'), amount='0.00')), ['BR-ES-D-3']),
    'BR-ES-D-4': (invoice(lines=line(cat='D', rate='0', keys=(('05', 'IVA'),)), tax_total=tt(subtotal('D', '0', '90.00', '0.00'), amount='0.00')), ['BR-ES-D-4']),
    'BR-ES-D-5': (invoice(lines=line(cat='D', rate='0', keys=(('05', 'IVA'),)), tax_total=tt(subtotal('D', '0', '100.00', '1.00'), amount='1.00')), ['BR-ES-D-5']),
    'BR-ES-D-6': (invoice(lines=line(cat='D', rate='0', keys=(('05', 'IVA'),)), tax_total=tt(subtotal('D', '5', '100.00', '0.00'), amount='0.00')), ['BR-ES-D-6']),
    'BR-ES-D-7': (invoice(lines=line(cat='D', rate='0', keys=(('05', 'IVA'),), ex_code='VATEX-EU-F'),
                          tax_total=tt(subtotal('D', '0', '100.00', '0.00', 'VATEX-EU-F'), amount='0.00')), ['BR-ES-D-7']),
    'BR-ES-F-1': (invoice(lines=line(cat='F', rate='0', keys=(('03', 'IVA'),))), ['BR-ES-F-1']),
    'BR-ES-F-2': (invoice(lines=line(cat='F', rate='10', keys=(('03', 'IVA'),)), tax_total=F_SUBS), ['BR-ES-F-2']),
    'BR-ES-F-4': (invoice(lines=line(cat='F', rate='0', keys=(('03', 'IVA'),)), tax_total=tt(subtotal('F', '0', '50.00', '0.00'), amount='0.00')), ['BR-ES-F-4']),
    'BR-ES-F-7': (invoice(lines=line(cat='F', rate='0', keys=(('03', 'IVA'),), ex_code='VATEX-EU-D'),
                          tax_total=tt(subtotal('F', '0', '100.00', '0.00', 'VATEX-EU-D'), amount='0.00')), ['BR-ES-F-7']),
}


def app_response(code='PAYMENT', effective='2026-11-20', statuses=None, condition_code=None, inv_id='A-2026/0001',
                 issue='2026-11-15', nif='B12345674', name='Empresa'):
    if statuses is None:
        statuses = [('DueDate', '2026-12-15'), ('ReceptionDate', '2026-11-16')]
    s = ('<?xml version="1.0" encoding="UTF-8"?>\n<ApplicationResponse ' + NS_AR + ' ' + NS_COMMON + '>'
         '<cbc:ID>MSG-1</cbc:ID><cbc:IssueDate>2026-11-21</cbc:IssueDate><cac:SenderParty/><cac:ReceiverParty/>'
         '<cac:DocumentResponse><cac:Response><cbc:ResponseCode>' + code + '</cbc:ResponseCode>')
    if effective:
        s += '<cbc:EffectiveDate>' + effective + '</cbc:EffectiveDate>'
    if condition_code:
        s += '<cac:Status><cbc:ConditionCode>' + condition_code + '</cbc:ConditionCode></cac:Status>'
    for attr, date in statuses:
        s += ('<cac:Status><cbc:ReferenceDate>' + date + '</cbc:ReferenceDate><cac:Condition><cbc:AttributeID>' + attr +
              '</cbc:AttributeID></cac:Condition></cac:Status>')
    s += '</cac:Response><cac:DocumentReference>'
    if inv_id:
        s += '<cbc:ID>' + inv_id + '</cbc:ID>'
    if issue:
        s += '<cbc:IssueDate>' + issue + '</cbc:IssueDate>'
    s += '<cbc:DocumentType>Invoice</cbc:DocumentType><cac:IssuerParty>'
    if nif:
        s += '<cac:PartyTaxScheme><cbc:CompanyID>' + nif + '</cbc:CompanyID><cac:TaxScheme/></cac:PartyTaxScheme>'
    if name:
        s += '<cac:PartyLegalEntity><cbc:RegistrationName>' + name + '</cbc:RegistrationName></cac:PartyLegalEntity>'
    return s + '</cac:IssuerParty></cac:DocumentReference></cac:DocumentResponse></ApplicationResponse>\n'


CASES_II = {
    'valid-payment': (app_response(), []),
    'valid-payment-shipment': (app_response(statuses=[('DueDate', '2026-12-15'), ('ShipmentDate', '2026-11-10')]), []),
    'valid-rejection': (app_response('REJECTION', statuses=[], condition_code='1'), []),
    'valid-settlement': (app_response('SETTLEMENT', statuses=[('ReceptionDate', '2026-11-16')]), []),
    'valid-default': (app_response('DEFAULT', effective='2026-12-15', statuses=[('ShipmentDate', '2026-11-10')]), []),
    'valid-cancel-payment': (app_response('CANCELPAYMENT', effective=None, statuses=[]), []),
    'BR-PAGO-1': (app_response(effective=None), ['BR-PAGO-1']),
    'BR-PAGO-3': (app_response(statuses=[('ReceptionDate', '2026-11-16')]), ['BR-PAGO-3']),
    'BR-PAGO-4': (app_response(statuses=[('DueDate', '2026-12-15'), ('ReceptionDate', '2026-11-14')]), ['BR-PAGO-4']),
    'BR-PAGO-7': (app_response(nif=None), ['BR-PAGO-7']),
    'BR-PAGO-9-none': (app_response(statuses=[('DueDate', '2026-12-15')]), ['BR-PAGO-9']),
    'BR-PAGO-9-both': (app_response(statuses=[('DueDate', '2026-12-15'), ('ReceptionDate', '2026-11-16'), ('ShipmentDate', '2026-11-10')]), ['BR-PAGO-9']),
    'BR-RECHAZO-1': (app_response('REJECTION', effective=None, statuses=[], condition_code='1'), ['BR-RECHAZO-1']),
    'BR-RECHAZO-3': (app_response('REJECTION', effective='2026-11-14', statuses=[], condition_code='1'), ['BR-RECHAZO-3']),
    'BR-RECHAZO-4': (app_response('REJECTION', statuses=[]), ['BR-RECHAZO-4']),
    'BR-RECHAZO-5': (app_response('REJECTION', statuses=[], condition_code='1', name=None), ['BR-RECHAZO-5']),
    'BR-COBRO-1': (app_response('SETTLEMENT', effective=None, statuses=[('ReceptionDate', '2026-11-16')]), ['BR-COBRO-1']),
    'BR-COBRO-3': (app_response('SETTLEMENT', statuses=[('ReceptionDate', '2026-11-01')]), ['BR-COBRO-3']),
    'BR-COBRO-4': (app_response('SETTLEMENT', statuses=[('ReceptionDate', '2026-11-16')], inv_id=None), ['BR-COBRO-4']),
    'BR-COBRO-6': (app_response('SETTLEMENT', statuses=[]), ['BR-COBRO-6']),
    'BR-IMPAGO-1': (app_response('DEFAULT', effective=None, statuses=[('ShipmentDate', '2026-11-10')]), ['BR-IMPAGO-1']),
    'BR-IMPAGO-3': (app_response('DEFAULT', statuses=[('ReceptionDate', '2026-11-01')]), ['BR-IMPAGO-3']),
    'BR-IMPAGO-4': (app_response('DEFAULT', statuses=[('ShipmentDate', '2026-11-10')], issue=None), ['BR-IMPAGO-4']),
    'BR-IMPAGO-6': (app_response('DEFAULT', statuses=[]), ['BR-IMPAGO-6']),
}


def write(folder, cases):
    target = os.path.join(HERE, folder)
    if os.path.isdir(target):
        shutil.rmtree(target)
    os.makedirs(target)
    expected = {}
    for name, (doc, ids) in cases.items():
        with open(os.path.join(target, name + '.xml'), 'w', encoding='utf-8') as f:
            f.write(doc)
        expected[name + '.xml'] = sorted(ids)
    with open(os.path.join(target, 'expected.json'), 'w', encoding='utf-8') as f:
        json.dump(expected, f, indent=2, ensure_ascii=False)
        f.write('\n')


if __name__ == '__main__':
    write('anexo-i', CASES_I)
    write('anexo-ii', CASES_II)
    print('Generated ' + str(len(CASES_I)) + ' Anexo I and ' + str(len(CASES_II)) + ' Anexo II test files')
