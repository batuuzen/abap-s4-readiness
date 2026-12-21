*&---------------------------------------------------------------------*
*& Sample written for this repository. Not client or SAP code.
*& Lists deliveries whose goods issue is still open.
*&---------------------------------------------------------------------*
REPORT z_delivery_status.

TYPES: BEGIN OF ty_delivery,
         vbeln TYPE likp-vbeln,
         kunnr TYPE likp-kunnr,
       END OF ty_delivery,
       BEGIN OF ty_customer,
         kunnr TYPE kna1-kunnr,
         name1 TYPE kna1-name1,
       END OF ty_customer.

DATA: lt_delivery TYPE STANDARD TABLE OF ty_delivery,
      ls_delivery TYPE ty_delivery,
      lt_customer TYPE STANDARD TABLE OF ty_customer,
      ls_customer TYPE ty_customer,
      lv_wbstk    TYPE likp-wbstk.

PARAMETERS p_vstel TYPE likp-vstel OBLIGATORY.

SELECT vbeln kunnr FROM likp
  INTO TABLE lt_delivery
  WHERE vstel = p_vstel.

SELECT kunnr name1 FROM kna1
  INTO TABLE lt_customer
  FOR ALL ENTRIES IN lt_delivery
  WHERE kunnr = lt_delivery-kunnr.

LOOP AT lt_delivery INTO ls_delivery.
  CLEAR lv_wbstk.
  SELECT SINGLE wbstk FROM vbuk
    INTO lv_wbstk
    WHERE vbeln = ls_delivery-vbeln.
  CHECK lv_wbstk <> 'C'.

  CLEAR ls_customer.
  READ TABLE lt_customer INTO ls_customer
    WITH KEY kunnr = ls_delivery-kunnr BINARY SEARCH.
  WRITE: / ls_delivery-vbeln, ls_customer-name1.
ENDLOOP.
