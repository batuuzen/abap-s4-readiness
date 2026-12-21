*&---------------------------------------------------------------------*
*& Sample written for this repository. Not client or SAP code.
*& Already S/4HANA-ready: the scanner should report nothing.
*&---------------------------------------------------------------------*
REPORT z_modern_example.

PARAMETERS p_vstel TYPE likp-vstel OBLIGATORY.

" A comment that mentions SELECT * FROM konv must be ignored.
SELECT FROM likp
         LEFT OUTER JOIN kna1 ON kna1~kunnr = likp~kunnr
  FIELDS likp~vbeln, kna1~name1
  WHERE likp~vstel = @p_vstel
    AND likp~wbstk <> 'C'
  ORDER BY likp~vbeln
  INTO TABLE @DATA(lt_open).

LOOP AT lt_open INTO DATA(ls_open).
  WRITE: / ls_open-vbeln, ls_open-name1.
ENDLOOP.
