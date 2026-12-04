# Codes used in KnowStocks_calc

This page lists the codes of the R&D files (`input/R&D/`) and of the outputs: technologies, sectors and countries.
It is generated from `input/R&D/RD_codes_definitions.xlsx`, which remains the reference.

## Technologies (`dimension: c_s_t`)

The R&D files by technology (`RDQ_c_s_t.csv`, `RDV_c_s_t.csv`) split the R&D of each country and manufacturing sector
(and J62_J63) by technology, from the technology classes of the patents. Each row is identified by
`VAR = RDQ_<country>_<sector>_<technology>_<family flags>`, e.g. `RDQ_AT_S19_TG11_G00`. The last field records the
technology families of the underlying patents: `G00` green, `0J0` J-tag, `0XW` WIPO digital, `OTH` other, and `GJ0` /
`GXW` green technologies whose patents are also J-tag / WIPO digital. The program sums over this field.

In `config.yaml`, `techs` takes codes of the table below (`[TJ11, TJ07]`), patterns (`["TG*"]` = all green
technologies, `["TJ*"]` = all J-tag technologies) or named groups (`{batteries_h2: [TG26, TG30, TG31]}`). Each entry
is one computation pass, written to `output/matrices/SRDQ_c_s_t/<entry>/`.

Each patent is counted once: a patent that is both green and ICT is counted under its green code (flag `GJ0` or
`GXW`), not under a `TJ` or `TW` code. The R&D of several technologies can therefore be added up in a group.


### Green technologies

| Code | Theme | Label | Original label |
|---|---|---|---|
| `TG01` | 0 - Adaptation to climate change | Coastal zones; at river basins | G_EvT_0_1 |
| `TG02` | 0 - Adaptation to climate change | Water conservation; efficient water supply; efficient water use | G_EvT_0_2 |
| `TG03` | 0 - Adaptation to climate change | Adapting or protecting infrastructure or their operation | G_EvT_0_3 |
| `TG04` | 0 - Adaptation to climate change | Adaptation technologies in agriculture, forestry, livestock or agro-food production | G_EvT_0_4 |
| `TG05` | 0 - Adaptation to climate change | In human health protection, e.g. against extreme weather | G_EvT_0_5 |
| `TG06` | 0 - Adaptation to climate change | Technologies having an indirect contribution to adaptation to climate change | G_EvT_0_6 |
| `TG07` | 1 - Environmental management (pollution abatement, waste, soil, monitoring) | Air pollution abatement from stationary sources | G_EvT_1_1_1 |
| `TG08` | 1 - Environmental management (pollution abatement, waste, soil, monitoring) | Air pollution abatement from mobile sources | G_EvT_1_1_2 |
| `TG09` | 1 - Environmental management (pollution abatement, waste, soil, monitoring) | Air pollution abatement - not elsewhere classified | G_EvT_1_1_3 |
| `TG10` | 1 - Environmental management (pollution abatement, waste, soil, monitoring) | Water pollution abatement | G_EvT_1_2 |
| `TG11` | 1 - Environmental management (pollution abatement, waste, soil, monitoring) | Waste management | G_EvT_1_3 |
| `TG12` | 1 - Environmental management (pollution abatement, waste, soil, monitoring) | Soil remediation | G_EvT_1_4 |
| `TG13` | 1 - Environmental management (pollution abatement, waste, soil, monitoring) | Environmental monitoring | G_EvT_1_5 |
| `TG14` | 2 - Energy generation, transmission and storage (climate change mitigation) | Wind energy | G_EvT_2_1_1 |
| `TG15` | 2 - Energy generation, transmission and storage (climate change mitigation) | Solar thermal energy | G_EvT_2_1_2 |
| `TG16` | 2 - Energy generation, transmission and storage (climate change mitigation) | Solar photovoltaic (PV) energy | G_EvT_2_1_3 |
| `TG17` | 2 - Energy generation, transmission and storage (climate change mitigation) | Solar thermal-PV hybrids | G_EvT_2_1_4 |
| `TG18` | 2 - Energy generation, transmission and storage (climate change mitigation) | Geothermal energy | G_EvT_2_1_5 |
| `TG19` | 2 - Energy generation, transmission and storage (climate change mitigation) | Marine energy | G_EvT_2_1_6 |
| `TG20` | 2 - Energy generation, transmission and storage (climate change mitigation) | Hydro energy | G_EvT_2_1_7 |
| `TG21` | 2 - Energy generation, transmission and storage (climate change mitigation) | Energy generation from non-fossil fuels | G_EvT_2_2 |
| `TG22` | 2 - Energy generation, transmission and storage (climate change mitigation) | Combustion technologies with mitigation potential | G_EvT_2_3 |
| `TG23` | 2 - Energy generation, transmission and storage (climate change mitigation) | Nuclear fusion reactors | G_EvT_2_4_1 |
| `TG24` | 2 - Energy generation, transmission and storage (climate change mitigation) | Nuclear fission reactors | G_EvT_2_4_2 |
| `TG25` | 2 - Energy generation, transmission and storage (climate change mitigation) | Efficient electrical power generation, transmission or distribution | G_EvT_2_5 |
| `TG26` | 2 - Energy generation, transmission and storage (climate change mitigation) | Batteries | G_EvT_2_6_1_1 |
| `TG27` | 2 - Energy generation, transmission and storage (climate change mitigation) | Capacitors | G_EvT_2_6_1_2 |
| `TG28` | 2 - Energy generation, transmission and storage (climate change mitigation) | Thermal energy storage | G_EvT_2_6_1_3 |
| `TG29` | 2 - Energy generation, transmission and storage (climate change mitigation) | Mechanical energy storage (e.g. flywheels or pressurised fluids) | G_EvT_2_6_1_4 |
| `TG30` | 2 - Energy generation, transmission and storage (climate change mitigation) | Hydrogen technology | G_EvT_2_6_2 |
| `TG31` | 2 - Energy generation, transmission and storage (climate change mitigation) | Fuel cells | G_EvT_2_6_3 |
| `TG32` | 2 - Energy generation, transmission and storage (climate change mitigation) | High-voltage direct current transmission | G_EvT_2_6_4 |
| `TG33` | 2 - Energy generation, transmission and storage (climate change mitigation) | Other energy conversion or management systems reducing GHG emissions | G_EvT_2_7 |
| `TG34` | 3 - Capture, storage or disposal of greenhouse gases | Capture or disposal of nitrous oxide (N2O) | G_EvT_3_1 |
| `TG35` | 3 - Capture, storage or disposal of greenhouse gases | Capture or disposal of methane (CH4) | G_EvT_3_2 |
| `TG36` | 3 - Capture, storage or disposal of greenhouse gases | Capture or disposal of fluorinated gases | G_EvT_3_3 |
| `TG37` | 3 - Capture, storage or disposal of greenhouse gases | Capture or disposal of carbon dioxide (CO2) | G_EvT_3_4 |
| `TG38` | 4 - Transportation | Conventional vehicles (internal combustion engine) | G_EvT_4_1_1 |
| `TG39` | 4 - Transportation | Hybrid vehicles | G_EvT_4_1_2 |
| `TG40` | 4 - Transportation | Electric vehicles | G_EvT_4_1_3 |
| `TG41` | 4 - Transportation | Fuel efficiency-improving vehicle design | G_EvT_4_1_4 |
| `TG42` | 4 - Transportation | Rail transport | G_EvT_4_2 |
| `TG43` | 4 - Transportation | Air transport | G_EvT_4_3 |
| `TG44` | 4 - Transportation | Maritime or waterways transport | G_EvT_4_4 |
| `TG45` | 4 - Transportation | Electric vehicle charging | G_EvT_4_5_1 |
| `TG46` | 4 - Transportation | Application of hydrogen technology to transportation | G_EvT_4_5_2 |
| `TG47` | 5 - Buildings | Integration of renewable energy sources in buildings | G_EvT_5_1 |
| `TG48` | 5 - Buildings | Energy efficiency in buildings | G_EvT_5_2 |
| `TG49` | 5 - Buildings | Architectural or constructional elements improving building thermal performance | G_EvT_5_3 |
| `TG50` | 5 - Buildings | Enabling technologies in buildings | G_EvT_5_4 |
| `TG51` | 6 - Wastewater treatment and waste management | Waste water treatment | G_EvT_6_1 |
| `TG52` | 6 - Wastewater treatment and waste management | Solid waste management | G_EvT_6_2 |
| `TG53` | 6 - Wastewater treatment and waste management | Enabling technologies for GHG mitigation | G_EvT_6_3 |
| `TG54` | 7 - Production or processing of goods | Technologies related to metal processing | G_EvT_7_1 |
| `TG55` | 7 - Production or processing of goods | Technologies relating to chemical industry | G_EvT_7_2 |
| `TG56` | 7 - Production or processing of goods | Technologies relating to oil refining and petrochemical industry | G_EvT_7_3 |
| `TG57` | 7 - Production or processing of goods | Production of cement | G_EvT_7_4_1 |
| `TG58` | 7 - Production or processing of goods | Production or processing of lime | G_EvT_7_4_2 |
| `TG59` | 7 - Production or processing of goods | Glass production | G_EvT_7_4_3 |
| `TG60` | 7 - Production or processing of goods | Ceramic production | G_EvT_7_4_4 |
| `TG61` | 7 - Production or processing of goods | Agriculture, livestock or agro-food industries | G_EvT_7_5 |
| `TG62` | 7 - Production or processing of goods | Production process for final industrial or consumer products | G_EvT_7_6 |
| `TG63` | 7 - Production or processing of goods | Climate change mitigation technologies for sector-wide applications | G_EvT_7_7 |
| `TG64` | 7 - Production or processing of goods | Enabling technologies with potential contribution to GHG mitigation | G_EvT_7_8 |
| `TG65` | 8 - Information and communication technologies (ICT) | Climate change mitigation in ICT | G_EvT_8 |
| `TG66` | 9 - Smart grids and systems integrating power, communication or ICT | Systems integrating power, communication or ICT technologies | G_EvT_9 |

### JTag technologies (ICT)

| Code | Label | Original label |
|---|---|---|
| `TJ01` | High-speed communication networks | J_JTag_1 |
| `TJ02` | Mobile communication technologies | J_JTag_2 |
| `TJ03` | Information and system security | J_JTag_3 |
| `TJ04` | Sensor and device networks | J_JTag_4 |
| `TJ05` | High-performance computing systems | J_JTag_5 |
| `TJ06` | Large-capacity, high-speed data storage | J_JTag_6 |
| `TJ07` | Large-scale data analysis technologies | J_JTag_7 |
| `TJ08` | Cognitive computing and semantic understanding | J_JTag_8 |
| `TJ09` | Human-machine interface technologies | J_JTag_9 |
| `TJ10` | Imaging and audio technologies | J_JTag_10 |
| `TJ11` | Communication and information devices | J_JTag_11 |
| `TJ12` | Electronic measurement technologies | J_JTag_12 |
| `TJ13` | Other ICT technologies | J_JTag_13 |

### WIPO technologies (digital / frontier)

| Code | Label | Original label |
|---|---|---|
| `TW01` | Artificial intelligence and machine learning systems | W_AI_ML |
| `TW02` | Large-scale data processing and analytics | W_BigData |
| `TW03` | Cloud-based computing and services | W_CloudComp |
| `TW04` | Quantum computing, sensing, and timing technologies | W_Quantum |
| `TW05` | Autonomous and self-operating systems | W_AutonmSys |
| `TW06` | Robotic systems and automation | W_Robots |
| `TW07` | Connected devices and Internet of Things | W_IoT |
| `TW08` | Digital technologies for smart cities | W_SmartCities |
| `TW09` | Distributed ledger and blockchain technologies | W_Blockchain |
| `TW10` | Virtual and augmented reality systems | W_Virt_Aug_Reality |

### Other technologies

| Code | Label | Original label |
|---|---|---|
| `T000` | Technologies outside Green, JTag, and digital | OTHERS |

## Sectors of the R&D files (NACE Rev. 2)

`RDQ_c_s.csv` / `RDV_c_s.csv` use the codes of the second column; the files by technology only cover manufacturing
and J62_J63, with the codes of the last column. A code made of several divisions (e.g. `C10_C12`) is their sum.

| Section | R&D code | NACE divisions | Content | Code in the c_s_t files |
|---|---|---|---|---|
| A Agriculture, forestry and fishing | `A` | 01-03 | Crop and animal production, hunting and related service activities (01); Forestry and logging (02); Fishing and aquaculture (03) |  |
| B Mining and quarrying | `B` | 05-09 | Mining of coal and lignite (05); Extraction of crude petroleum and natural gas (06); Mining of metal ores (07); Other mining and quarrying (08); Mining support service activities (09) |  |
| C Manufacturing | `C10_C12` | 10-12 | Manufacture of food products (10); beverages (11); tobacco products (12) | `S10` |
|  | `C13_C15` | 13-15 | Manufacture of textiles (13); wearing apparel (14); leather and related products (15) | `S13` |
|  | `C16_C18` | 16-18 | Manufacture of wood and of products of wood and cork, except furniture; articles of straw and plaiting materials (16); paper and paper products (17); Printing and reproduction of recorded media (18) | `S16` |
|  | `C19` | 19 | Manufacture of coke and refined petroleum products | `S19` |
|  | `C20` | 20 | Manufacture of chemicals and chemical products | `S20` |
|  | `C21` | 21 | Manufacture of basic pharmaceutical products and pharmaceutical preparations | `S21` |
|  | `C22` | 22 | Manufacture of rubber and plastic products | `S22` |
|  | `C23` | 23 | Manufacture of other non-metallic mineral products | `S23` |
|  | `C24` | 24 | Manufacture of basic metals | `S24` |
|  | `C25` | 25 | Manufacture of fabricated metal products, except machinery and equipment | `S25` |
|  | `C261` | 26.1 | Manufacture of electronic components and boards | `261` |
|  | `C262` | 26.2 | Manufacture of computers and peripheral equipment | `262` |
|  | `C263` | 26.3 | Manufacture of communication equipment | `263` |
|  | `C264` | 26.4 | Manufacture of consumer electronics | `264` |
|  | `C265` | 26.5 | Manufacture of instruments and appliances for measuring, testing and navigation; watches and clocks | `265` |
|  | `C266` | 26.6 | Manufacture of irradiation, electromedical and electrotherapeutic equipment | `266` |
|  | `C267` | 26.7 | Manufacture of optical instruments and photographic equipment | `267` |
|  | `C268` | 26.8 | Manufacture of magnetic and optical media | `268` |
|  | `C27` | 27 | Manufacture of electrical equipment | `S27` |
|  | `C28` | 28 | Manufacture of machinery and equipment n.e.c. | `S28` |
|  | `C29` | 29 | Manufacture of motor vehicles, trailers and semi-trailers | `S29` |
|  | `C30` | 30 | Manufacture of other transport equipment | `S30` |
|  | `C31_C33` | 31-33 | Manufacture of furniture (31); Other manufacturing (32); Repair and installation of machinery and equipment (33) | `S31` |
| D Electricity, gas, steam and air conditioning supply | `D` | 35 | Electricity, gas, steam and air conditioning supply |  |
| E Water supply; sewerage, waste management and remediation activities | `E36` | 36 | Water collection, treatment and supply |  |
|  | `E37_E39` | 37-39 | Sewerage (37); Waste collection, treatment and disposal activities; materials recovery (38); Remediation activities and other waste management services (39) |  |
| F Construction | `F` | 41-43 | Construction of buildings (41); Civil engineering (42); Specialised construction activities (43) |  |
| G Wholesale and retail trade; repair of motor vehicles and motorcycles | `G` | 45-47 | Wholesale and retail trade and repair of motor vehicles and motorcycles (45); Wholesale trade, except of motor vehicles and motorcycles (46); Retail trade, except of motor vehicles and motorcycles (47). Class 47.91 is given separately as G4791 |  |
|  | `G4791` | 47.91 | Retail sale via mail order houses or via Internet |  |
| H Transportation and storage | `H49` | 49 | Land transport and transport via pipelines |  |
|  | `H50` | 50 | Water transport |  |
|  | `H51` | 51 | Air transport |  |
|  | `H52` | 52 | Warehousing and support activities for transportation |  |
|  | `H53` | 53 | Postal and courier activities |  |
| I Accommodation and food service activities | `I` | 55-56 | Accommodation (55); Food and beverage service activities (56) |  |
| J Information and communication | `J58` | 58 | Publishing activities |  |
|  | `J59_J60` | 59-60 | Motion picture, video and television programme production, sound recording and music publishing activities (59); Programming and broadcasting activities (60) |  |
|  | `J61` | 61 | Telecommunications |  |
|  | `J62_J63` | 62-63 | Computer programming, consultancy and related activities (62); Information service activities (63) | `S62` |
| K Financial and insurance activities | `K` | 64-66 | Financial service activities, except insurance and pension funding (64); Insurance, reinsurance and pension funding, except compulsory social security (65); Activities auxiliary to financial services and insurance activities (66) |  |
| L Real estate activities | `L` | 68 | Real estate activities |  |
| M Professional, scientific and technical activities | `M69_M70` | 69-70 | Legal and accounting activities (69); Activities of head offices; management consultancy activities (70) |  |
|  | `M71` | 71 | Architectural and engineering activities; technical testing and analysis |  |
|  | `M72` | 72 | Scientific research and development |  |
|  | `M73_M75` | 73-75 | Advertising and market research (73); Other professional, scientific and technical activities (74); Veterinary activities (75) |  |
| N Administrative and support service activities | `N` | 77-82 | Rental and leasing activities (77); Employment activities (78); Travel agency, tour operator and other reservation service and related activities (79); Security and investigation activities (80); Services to buildings and landscape activities (81); Office administrative, office support and other business support activities (82) |  |
| O Public administration and defence; compulsory social security | `O` | 84 | Public administration and defence; compulsory social security |  |
| P Education | `P` | 85 | Education |  |
| Q Human health and social work activities | `Q86` | 86 | Human health activities |  |
|  | `Q87_Q88` | 87-88 | Residential care activities (87); Social work activities without accommodation (88) |  |
| R Arts, entertainment and recreation | `R` | 90-93 | Creative, arts and entertainment activities (90); Libraries, archives, museums and other cultural activities (91); Gambling and betting activities (92); Sports activities and amusement and recreation activities (93) |  |
| S Other service activities | `S` | 94-96 | Activities of membership organisations (94); Repair of computers and personal and household goods (95); Other personal service activities (96) |  |
| T Activities of households as employers; undifferentiated goods- and services-producing activities of households for own use | `T` | 97-98 | Activities of households as employers of domestic personnel (97); Undifferentiated goods- and services-producing activities of private households for own use (98) |  |
| U Activities of extraterritorial organisations and bodies | `U` | 99 | Activities of extraterritorial organisations and bodies |  |

## Common sectors of the outputs (`_agg` files and knowledge panels)

Each database is first mapped to its own working classification (`mapping/<BASE>/base_to_common.xlsx`), then to
33 sectors common to all the databases (`mapping/<BASE>/common_to_final.xlsx`), so that the results can be compared
and pooled. The patent-citation data only cover manufacturing (and a few codes of F and J62).

| Common sector | R&D codes included | Content |
|---|---|---|
| `A` | A | Agriculture, forestry and fishing |
| `B` | B | Mining and quarrying |
| `C10_C12` | C10_C12 | Food products, beverages, tobacco |
| `C13_C15` | C13_C15 | Textiles, wearing apparel, leather |
| `C16_C18` | C16_C18 | Wood, paper, printing |
| `C19` | C19 | Coke and refined petroleum products |
| `C20+C21` | C20, C21 | Chemicals and pharmaceutical products |
| `C22` | C22 | Rubber and plastic products |
| `C23` | C23 | Other non-metallic mineral products |
| `C24` | C24 | Basic metals |
| `C25` | C25 | Fabricated metal products |
| `C26` | C261 to C268 | Computer, electronic and optical products |
| `C27` | C27 | Electrical equipment |
| `C28` | C28 | Machinery and equipment n.e.c. |
| `C29` | C29 | Motor vehicles, trailers and semi-trailers |
| `C30` | C30 | Other transport equipment |
| `C31_C33` | C31_C33 | Furniture, other manufacturing, repair and installation |
| `D` | D | Electricity, gas, steam and air conditioning |
| `E` | E36, E37_E39 | Water supply, sewerage, waste |
| `F` | F | Construction |
| `G` | G, G4791 | Wholesale and retail trade |
| `H49` | H49 | Land transport |
| `H50` | H50 | Water transport |
| `H51` | H51 | Air transport |
| `H52` | H52 | Warehousing and support activities for transportation |
| `H53+J` | H53, J58, J59_J60, J61, J62_J63 | Postal and courier activities; information and communication |
| `I` | I | Accommodation and food services |
| `K` | K | Financial and insurance activities |
| `L` | L | Real estate |
| `M+N` | M69_M70, M71, M72, M73_M75, N | Professional, scientific and technical activities; administrative and support services |
| `O+U` | O, U | Public administration and defence; extraterritorial organisations |
| `P` | P | Education |
| `Q` | Q86, Q87_Q88 | Human health and social work |
| `R+S+T` | R, S, T | Arts and recreation; other services; households as employers |

## Countries

Two-letter codes of the R&D files and of the outputs. `RW` (rest of the world) gathers the countries that are
not a region of a database (mapping files `rd_to_common.xlsx`), so that their R&D is kept:

| Database | R&D countries mapped to `RW` |
|---|---|
| EXIOBASE, CAPITAL | CL, IL, IS, SG |
| FIGARO | CL, IL, IS, SG, TW |
| GTAP, FDI | IS |
| OECD ICIO, patent citations | none |

In the databases, `RW` also covers countries without R&D data: only the R&D of the countries above is attributed to it.
The patent-citation metric drops `RW`.

| Code | Country |
|---|---|
| `AT` | Austria |
| `AU` | Australia |
| `BE` | Belgium |
| `BG` | Bulgaria |
| `BR` | Brazil |
| `CA` | Canada |
| `CH` | Switzerland |
| `CL` | Chile |
| `CN` | China |
| `CY` | Cyprus |
| `CZ` | Czechia |
| `DE` | Germany |
| `DK` | Denmark |
| `EE` | Estonia |
| `ES` | Spain |
| `FI` | Finland |
| `FR` | France |
| `GR` | Greece |
| `HR` | Croatia |
| `HU` | Hungary |
| `IE` | Ireland |
| `IL` | Israel |
| `IN` | India |
| `IS` | Iceland |
| `IT` | Italy |
| `JP` | Japan |
| `KR` | Korea (Republic of) |
| `LT` | Lithuania |
| `LU` | Luxembourg |
| `LV` | Latvia |
| `MT` | Malta |
| `MX` | Mexico |
| `NL` | Netherlands |
| `NO` | Norway |
| `PL` | Poland |
| `PT` | Portugal |
| `RO` | Romania |
| `RU` | Russian Federation |
| `SE` | Sweden |
| `SG` | Singapore |
| `SI` | Slovenia |
| `SK` | Slovakia |
| `TW` | Chinese Taipei (Taiwan) |
| `UK` | United Kingdom |
| `US` | United States |
| `RW` | Rest of the world |
