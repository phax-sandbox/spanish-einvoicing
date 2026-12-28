<?xml version="1.0" encoding="UTF-8"?>
<!--

    Copyright (C) 2026 Philip Helger (www.helger.com)
    philip[at]helger[dot]com

    Licensed under the Apache License, Version 2.0 (the "License");
    you may not use this file except in compliance with the License.
    You may obtain a copy of the License at

            http://www.apache.org/licenses/LICENSE-2.0

    Unless required by applicable law or agreed to in writing, software
    distributed under the License is distributed on an "AS IS" BASIS,
    WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
    See the License for the specific language governing permissions and
    limitations under the License.

-->
<!--
  Unofficial Schematron of the AEAT business rules for Anexo II of Orden HAC/1028/2026
  (payment, rejection, settlement and default messages, UBL 2.5 ApplicationResponse).

  Source of the rules: "Reglas de negocio Anexo II OM SPFE", version 0.2 of 2026-12-22 (AEAT, draft).
  Source of the UBL paths: Anexo II of Orden HAC/1028/2026 (BOE-A-2026-20587).

  The assertion texts are the rule descriptions of the AEAT document, verbatim in Spanish.
  The rules that need the submission date or data stored in the SPFE are not implemented; see README.md.
-->
<schema xmlns="http://purl.oclc.org/dsdl/schematron"
        xmlns:xs="http://www.w3.org/2001/XMLSchema"
        queryBinding="xslt2">
  <title>SPFE - Reglas de negocio Anexo II (v0.2, 2026-12-22)</title>

  <ns prefix="ar" uri="urn:oasis:names:specification:ubl:schema:xsd:ApplicationResponse-2"/>
  <ns prefix="cac" uri="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"/>
  <ns prefix="cbc" uri="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2"/>
  <ns prefix="xs" uri="http://www.w3.org/2001/XMLSchema"/>

  <pattern id="es-anexo-ii">
    <rule context="/ar:ApplicationResponse/cac:DocumentResponse">
      <let name="code" value="normalize-space(cac:Response/cbc:ResponseCode)"/>
      <let name="effective" value="cac:Response/cbc:EffectiveDate"/>
      <let name="status" value="cac:Response/cac:Status"/>
      <let name="dueDate" value="$status[cac:Condition/normalize-space(cbc:AttributeID) = 'DueDate']/cbc:ReferenceDate"/>
      <let name="shipmentDate" value="$status[cac:Condition/normalize-space(cbc:AttributeID) = 'ShipmentDate']/cbc:ReferenceDate"/>
      <let name="receptionDate" value="$status[cac:Condition/normalize-space(cbc:AttributeID) = 'ReceptionDate']/cbc:ReferenceDate"/>
      <let name="docRef" value="cac:DocumentReference"/>
      <let name="invIssueDate" value="if ($docRef[1]/cbc:IssueDate castable as xs:date) then xs:date($docRef[1]/cbc:IssueDate) else ()"/>
      <let name="okInvoice" value="normalize-space($docRef[1]/cbc:ID) != '' and exists($docRef[1]/cbc:IssueDate) and normalize-space($docRef[1]/cac:IssuerParty/cac:PartyTaxScheme/cbc:CompanyID) != '' and normalize-space($docRef[1]/cac:IssuerParty/cac:PartyLegalEntity/cbc:RegistrationName) != ''"/>
      <let name="okReception" value="every $d in $receptionDate satisfies (empty($invIssueDate) or not($d castable as xs:date) or xs:date($d) ge $invIssueDate)"/>
      <let name="oneOfDates" value="count(($shipmentDate, $receptionDate)) = 1"/>

      <!-- 2.2 Mensaje de pago - destinatario -->
      <assert id="BR-PAGO-1" flag="fatal" test="$code != 'PAYMENT' or exists($effective)">[BR-PAGO-1]-El mensaje debe incluir una “fecha de efecto”.</assert>
      <assert id="BR-PAGO-3" flag="fatal" test="$code != 'PAYMENT' or exists($dueDate)">[BR-PAGO-3]-El mensaje debe incluir una “fecha de vencimiento del plazo de pago”.</assert>
      <assert id="BR-PAGO-4" flag="fatal" test="$code != 'PAYMENT' or $okReception">[BR-PAGO-4]-Si el mensaje incluye una “fecha de recepción de la factura”, esta debe ser igual o posterior a la fecha de expedición de la factura que se informa.</assert>
      <assert id="BR-PAGO-7" flag="fatal" test="$code != 'PAYMENT' or $okInvoice">[BR-PAGO-7]-El mensaje debe incluir un grupo de “Factura informada”, que contenga necesariamente los campos “Número de factura (ID)”, “Fecha de expedición de la factura”, “NIF emisor” y “Nombre/Razón social del emisor”.</assert>
      <assert id="BR-PAGO-9" flag="fatal" test="$code != 'PAYMENT' or $oneOfDates">[BR-PAGO-9]-Los campos “fecha de recepción de las mercancías o de los servicios prestados” y “fecha de recepción de la factura” son alternativos entre sí, debe informarse uno u otro.</assert>

      <!-- 2.3 Mensaje de rechazo - destinatario -->
      <assert id="BR-RECHAZO-1" flag="fatal" test="$code != 'REJECTION' or exists($effective)">[BR-RECHAZO-1]-El mensaje debe incluir una “fecha de rechazo”.</assert>
      <assert id="BR-RECHAZO-3" flag="fatal" test="$code != 'REJECTION' or empty($invIssueDate) or not($effective castable as xs:date) or xs:date($effective) ge $invIssueDate">[BR-RECHAZO-3]-La “fecha de rechazo” debe ser igual o posterior a la “fecha de expedición de la factura”.</assert>
      <assert id="BR-RECHAZO-4" flag="fatal" test="$code != 'REJECTION' or normalize-space(($status/cbc:ConditionCode)[1]) != ''">[BR-RECHAZO-4]-El mensaje debe incluir un “motivo de rechazo”.</assert>
      <assert id="BR-RECHAZO-5" flag="fatal" test="$code != 'REJECTION' or $okInvoice">[BR-RECHAZO-5]-El mensaje debe incluir un grupo de “Factura informada”, que contenga necesariamente los campos “Número de factura (ID)”, “Fecha de expedición de la factura”, “NIF emisor” y “Nombre/Razón social del emisor”.</assert>

      <!-- 2.4 Mensaje de cobro - emisor -->
      <assert id="BR-COBRO-1" flag="fatal" test="$code != 'SETTLEMENT' or exists($effective)">[BR-COBRO-1]-El mensaje debe incluir una “fecha de cobro”.</assert>
      <assert id="BR-COBRO-3" flag="fatal" test="$code != 'SETTLEMENT' or $okReception">[BR-COBRO-3]-Si el mensaje incluye una “fecha de recepción de la factura”, esta debe ser igual o posterior a la fecha de expedición de la factura que se informa.</assert>
      <assert id="BR-COBRO-4" flag="fatal" test="$code != 'SETTLEMENT' or $okInvoice">[BR-COBRO-4]-El mensaje debe incluir un grupo de “Factura informada”, que contenga necesariamente los campos “Número de factura (ID)”, “Fecha de expedición de la factura”, “NIF emisor” y “Nombre/Razón social del emisor”.</assert>
      <assert id="BR-COBRO-6" flag="fatal" test="$code != 'SETTLEMENT' or $oneOfDates">[BR-COBRO-6]-Los campos “fecha de recepción de las mercancías o de los servicios prestados” y “fecha de recepción de la factura” son alternativos entre sí, debe informarse uno u otro.</assert>

      <!-- 2.5 Mensaje de impago - emisor -->
      <assert id="BR-IMPAGO-1" flag="fatal" test="$code != 'DEFAULT' or exists($effective)">[BR-IMPAGO-1]-El mensaje debe incluir una “fecha de vencimiento del pago”.</assert>
      <assert id="BR-IMPAGO-3" flag="fatal" test="$code != 'DEFAULT' or $okReception">[BR-IMPAGO-3]-Si el mensaje incluye una “fecha de recepción de la factura”, esta debe ser igual o posterior a la fecha de expedición de la factura que se informa.</assert>
      <assert id="BR-IMPAGO-4" flag="fatal" test="$code != 'DEFAULT' or $okInvoice">[BR-IMPAGO-4]-El mensaje debe incluir un grupo de “Factura informada”, que contenga necesariamente los campos “Número de factura (ID)”, “Fecha de expedición de la factura”, “NIF emisor” y “Nombre/Razón social del emisor”.</assert>
      <assert id="BR-IMPAGO-6" flag="fatal" test="$code != 'DEFAULT' or $oneOfDates">[BR-IMPAGO-6]-Los campos “fecha de recepción de las mercancías o de los servicios prestados” y “fecha de recepción de la factura” son alternativos entre sí, debe informarse uno u otro.</assert>
    </rule>
  </pattern>
</schema>
