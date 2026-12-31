       IDENTIFICATION DIVISION.
       PROGRAM-ID. PRICE.
      * Reads a price and a quantity, and shows the total.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 PRICE-IN PIC 9(4).
       01 QTY-IN PIC 9(4).
       01 TOTAL PIC 9(4).
       PROCEDURE DIVISION.
           ACCEPT PRICE-IN.
           ACCEPT QTY-IN.
           COMPUTE TOTAL = PRICE-IN + QTY-IN
           DISPLAY TOTAL
           STOP RUN
