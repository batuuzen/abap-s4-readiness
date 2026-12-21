*&---------------------------------------------------------------------*
*& Sample written for this repository. Not client or SAP code.
*& Totals the freight condition for the sales orders of one day.
*&---------------------------------------------------------------------*
REPORT z_order_conditions.

TABLES vbak.

DATA: lt_order TYPE STANDARD TABLE OF vbak,
      lt_cond  TYPE STANDARD TABLE OF konv,
      ls_cond  TYPE konv,
      lv_total TYPE p LENGTH 15 DECIMALS 2.

PARAMETERS: p_erdat TYPE vbak-erdat OBLIGATORY,
            p_kschl TYPE konv-kschl OBLIGATORY.

SELECT * FROM vbak INTO TABLE lt_order
  WHERE erdat = p_erdat.

IF lt_order IS NOT INITIAL.
  SELECT * FROM konv INTO TABLE lt_cond
    FOR ALL ENTRIES IN lt_order
    WHERE knumv = lt_order-knumv
      AND kschl = p_kschl.
ENDIF.

LOOP AT lt_cond INTO ls_cond.
  lv_total = lv_total + ls_cond-kwert.
ENDLOOP.
WRITE: / 'Total freight:', lv_total.
