# Local Weather View – New Zealand trial

[Explore the 1 km Cook Strait forecast](https://localweatherview.neilgordon.me/?nz=1) or [the 5 km national forecast](https://localweatherview.neilgordon.me/?nz=5).

Experimental WRF forecasts for visualisation start at T+30 and grow in whole hours to T+54. The public viewer uses 20-minute frames for the 1 km nest and hourly frames nationally. GitHub Pages serves the newest run and keeps the preceding run when both fit. Checksummed release assets contain the initial forecast and subsequent extensions. The large archived files on this branch predate automated publication.

WRF forecast by Neil Gordon. Contains modified [ECMWF open data](https://www.ecmwf.int/en/forecasts/datasets/open-data) © ECMWF 2026, IFS initial and boundary conditions. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). ECMWF does not endorse this product. Derived weather fields are quantised for the [open source browser viewer](https://github.com/tehoro/local-weather-view).

The optional `temperature` manifest flag indicates a temperature section following all the original frames in each chunk. The assembler preserves frame offsets across partial updates. [Forecast format and camera interpolation](https://github.com/tehoro/local-weather-view/blob/main/docs/new-zealand.md).
