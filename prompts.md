Generate the 3 NQ analysis charts in sequence:



1\. Set chart symbol to BLACKBULL:USTEC.F



2\. M5 chart with Fibo levels:

&#x20;  - Set timeframe to 5

&#x20;  - Get 300 M5 bars (summary=false)

&#x20;  - Get pine labels with study\_filter="JCO NY Amplitude Levels"

&#x20;  - Run scripts\\chart\_generator.py with --days 2 --timeframe M5

&#x20;  - Output to C:\\Users\\jcornier\\Downloads\\nq\_m5.png



3\. H4 chart with HTF zones:

&#x20;  - Set timeframe to 240

&#x20;  - Get 300 H4 bars (summary=false)

&#x20;  - Get pine boxes with study\_filter="HTF Swing Zones"

&#x20;  - Run scripts\\chart\_generator.py with --days 0 --timeframe H4

&#x20;  - Output to C:\\Users\\jcornier\\Downloads\\nq\_h4.png



4\. Daily chart, no levels:

&#x20;  - Set timeframe to 1D

&#x20;  - Get 300 Daily bars (summary=false)

&#x20;  - Run scripts\\chart\_generator.py with bars only (no levels, no boxes), --days 0 --timeframe D

&#x20;  - Output to C:\\Users\\jcornier\\Downloads\\nq\_daily.png



After all 3 charts are generated, confirm the 3 files exist in Downloads.

