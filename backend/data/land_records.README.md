# Land Records — Mock Demo Data Reference

This file lists all demo land records available for the FarmerPulse land record lookup feature.
Records are stored in [`land_records.json`](./land_records.json) and loaded by the service layer at startup.

## Key Details

- **Total records**: 74 across 20 states
- **Area unit in JSON**: Acres (`landAreaAcres`). The API converts to hectares (`landArea`) automatically.
- **ULPINs**: 14-digit numeric Bhu-Aadhaar format. First 2 digits = state LGD code.
- **Polygons**: WGS-84 `[lat, lng]`, 5-point closed loop, area-scaled to acreage.
- **Crops**: Agro-zone-correct; must exist in frontend `CROP_TYPES`.
- **Coordinates**: All point to real rural agricultural land (2-15km from nearest town center), not urban areas.

## State LGD Codes

| Code | State | Code | State |
|------|-------|------|-------|
| 02 | Himachal Pradesh | 21 | Odisha |
| 03 | Punjab | 22 | Chhattisgarh |
| 05 | Uttarakhand | 23 | Madhya Pradesh |
| 06 | Haryana | 24 | Gujarat |
| 08 | Rajasthan | 27 | Maharashtra |
| 09 | Uttar Pradesh | 28 | Andhra Pradesh |
| 10 | Bihar | 29 | Karnataka |
| 18 | Assam | 32 | Kerala |
| 19 | West Bengal | 33 | Tamil Nadu |
| 20 | Jharkhand | 36 | Telangana |

## Demo Records

| State | Survey No. | ULPIN | Acres | Location (Village, Taluka, District) | Crop |
|-------|-----------|-------|-------|--------------------------------------|------|
| Maharashtra | `12/4A` | `27070234567891` | 4.50 | Pirangut, Mulshi, Pune | Sugarcane |
| Maharashtra | `27/1B` | `27041587623490` | 3.10 | Nimgaon, Rahata, Ahmednagar | Onion |
| Maharashtra | `85/2` | `27082145963781` | 5.20 | Malegaon Khurd, Baramati, Pune | Sugarcane |
| Maharashtra | `143/A` | `27053698712045` | 2.80 | Talegaon, Igatpuri, Nashik | Onion |
| Gujarat | `45/2` | `24061893247560` | 5.00 | Bhalchhel, Talala, Gir Somnath | Groundnut |
| Gujarat | `88/A` | `24082374561089` | 3.50 | Navli, Anand, Anand | Tobacco |
| Gujarat | `112/3` | `24039871254603` | 6.00 | Kothariya, Gondal, Rajkot | Cotton |
| Gujarat | `67/1` | `24053126789412` | 4.20 | Madhi, Bardoli, Surat | Sugarcane |
| Karnataka | `136/2` | `29047812365490` | 4.00 | Hanbal, Sakleshpur, Hassan | Coffee |
| Karnataka | `54/3A` | `29082567134098` | 2.75 | Hullahalli, Nanjangud, Mysuru | Ragi |
| Karnataka | `201/1` | `29061234897056` | 5.50 | Tadakod, Dharwad, Dharwad | Cotton |
| Karnataka | `78/2B` | `29073498126750` | 3.80 | Basaralu, Mandya, Mandya | Paddy |
| Punjab | `22//6` | `03058912467350` | 5.00 | Hambran, Ludhiana, Ludhiana | Wheat |
| Punjab | `9//1` | `03041267893054` | 6.20 | Talwandi Rai Bhoi, Sultanpur Lodhi, Kapurthala | Rice |
| Punjab | `35//4` | `03082345678190` | 7.50 | Daulatpur, Moga, Moga | Wheat |
| Punjab | `118//2` | `03069178234560` | 4.80 | Chohla Sahib, Patti, Tarn Taran | Paddy |
| Rajasthan | `301` | `08047823156940` | 8.50 | Vatika, Sanganer, Jaipur | Bajra |
| Rajasthan | `67` | `08062198734501` | 3.80 | Lohawat, Phalodi, Jodhpur | Mustard |
| Rajasthan | `455` | `08031456789023` | 6.00 | Roopangarh, Kishangarh, Ajmer | Wheat |
| Rajasthan | `189` | `08083924567810` | 4.50 | Galiyakot, Dungarpur, Dungarpur | Maize |
| Uttar Pradesh | `512/1` | `09051234876930` | 2.60 | Mahona, Bakshi Ka Talab, Lucknow | Sugarcane |
| Uttar Pradesh | `78/3` | `09082367145089` | 4.00 | Rajpura, Chandausi, Sambhal | Wheat |
| Uttar Pradesh | `245` | `09043891267054` | 3.50 | Dostpur, Sultanpur, Sultanpur | Paddy |
| Uttar Pradesh | `156/2` | `09074562318097` | 5.00 | Kopaganj, Mau, Mau | Sugarcane |
| Madhya Pradesh | `43/3` | `23061789234560` | 5.30 | Sultanpur, Berasia, Bhopal | Soybean |
| Madhya Pradesh | `167/1` | `23082345176890` | 7.00 | Khirkiya, Harda, Harda | Wheat |
| Madhya Pradesh | `89/2` | `23043567891024` | 4.50 | Nagda, Ujjain, Ujjain | Soybean |
| Madhya Pradesh | `234` | `23079812345067` | 3.80 | Patharia, Damoh, Damoh | Chickpea |
| Tamil Nadu | `78/1A` | `33048912367050` | 2.10 | Zamin Uthukuli, Pollachi, Coimbatore | Coconut |
| Tamil Nadu | `145/2` | `33072345891064` | 3.50 | Thiruvaiyaru, Thanjavur, Thanjavur | Paddy |
| Tamil Nadu | `212/3B` | `33061789234508` | 4.00 | Oddanchatram, Dindigul, Dindigul | Coconut |
| Tamil Nadu | `56/1` | `33083456712090` | 2.80 | Ilayangudi, Sivaganga, Sivaganga | Paddy |
| West Bengal | `110/4` | `19042378916054` | 1.90 | Deganga, Barasat, North 24 Parganas | Jute |
| West Bengal | `78/2` | `19081234567930` | 2.50 | Narayanpur, Kalna, Purba Bardhaman | Paddy |
| West Bengal | `234/1` | `19063789124057` | 3.20 | Karandighi, Raiganj, Uttar Dinajpur | Jute |
| West Bengal | `56/3` | `19057891234068` | 2.00 | Ramnagar, Contai, Purba Medinipur | Paddy |
| Haryana | `56/7` | `06048923156780` | 7.00 | Hailymandi, Pataudi, Gurugram | Paddy |
| Haryana | `23/4` | `06082367914053` | 5.50 | Kabri, Panipat, Panipat | Wheat |
| Haryana | `112` | `06031245789064` | 8.00 | Ladwa, Hisar, Hisar | Cotton |
| Haryana | `89/1` | `06073891264057` | 6.50 | Loharu, Bhiwani, Bhiwani | Bajra |
| Bihar | `45/112` | `10042378561090` | 3.50 | Amhara, Bihta, Patna | Paddy |
| Bihar | `23/89` | `10081234967053` | 2.80 | Makhdumpur, Jehanabad, Jehanabad | Maize |
| Bihar | `67/201` | `10063789245017` | 4.50 | Kalyanpur, Samastipur, Samastipur | Wheat |
| Bihar | `12/56` | `10057812346098` | 2.20 | Jhanjharpur, Madhubani, Madhubani | Paddy |
| Odisha | `78/34` | `21048923167054` | 3.00 | Gangapada, Jatni, Khordha | Paddy |
| Odisha | `112/67` | `21082345916073` | 2.50 | Bhanjanagar, Berhampur, Ganjam | Paddy |
| Odisha | `45/23` | `21063178924058` | 4.00 | Nilgiri, Balasore, Balasore | Paddy |
| Odisha | `89/45` | `21079812365041` | 5.50 | Jujumura, Sambalpur, Sambalpur | Paddy |
| Telangana | `156/2` | `36042189367054` | 3.50 | Mamidipalli, Shamshabad, Rangareddy | Cotton |
| Telangana | `89/1A` | `36081234578093` | 4.20 | Miryalguda, Nalgonda, Nalgonda | Paddy |
| Telangana | `234/3` | `36063789214057` | 2.80 | Hasanparthy, Hanamkonda, Warangal | Chilli |
| Telangana | `67/2` | `36079812365048` | 5.00 | Dichpally, Nizamabad, Nizamabad | Paddy |
| Andhra Pradesh | `123/1` | `28041278963054` | 4.00 | Pedanandipadu, Guntur, Guntur | Chilli |
| Andhra Pradesh | `78/2A` | `28082345917063` | 3.50 | Darsi, Ongole, Prakasam | Cotton |
| Andhra Pradesh | `201/3` | `28063789124057` | 5.00 | Muthukur, Nellore, Nellore | Paddy |
| Andhra Pradesh | `45/1B` | `28079812356041` | 2.80 | Mandapeta, Rajahmundry, East Godavari | Paddy |
| Kerala | `78/1A-2` | `32041789236054` | 2.50 | Purakkad, Ambalappuzha, Alappuzha | Coconut |
| Kerala | `45/3B-1` | `32082345671093` | 3.80 | Thirunelly, Mananthavady, Wayanad | Coffee |
| Kerala | `112/2A-4` | `32063178924057` | 4.20 | Chittur, Palakkad, Palakkad | Paddy |
| Chhattisgarh | `34/78` | `22041893267054` | 4.50 | Kurud, Dhamtari, Dhamtari | Paddy |
| Chhattisgarh | `67/123` | `22082367145093` | 3.20 | Takhatpur, Bilaspur, Bilaspur | Paddy |
| Chhattisgarh | `89/56` | `22063789124057` | 5.80 | Dongargarh, Rajnandgaon, Rajnandgaon | Soybean |
| Jharkhand | `23/45` | `20041278936054` | 3.00 | Bero, Ranchi, Ranchi | Paddy |
| Jharkhand | `56/78` | `20082345671093` | 2.50 | Goilkera, Chaibasa, West Singhbhum | Paddy |
| Jharkhand | `112/34` | `20063789124057` | 4.00 | Kisko, Lohardaga, Lohardaga | Maize |
| Uttarakhand | `78/3` | `05041893267054` | 2.00 | Agastyamuni, Rudraprayag, Rudraprayag | Wheat |
| Uttarakhand | `45/1` | `05082345671093` | 1.80 | Dwarahat, Almora, Almora | Paddy |
| Uttarakhand | `112/2` | `05063789124057` | 3.50 | Vikasnagar, Dehradun, Dehradun | Wheat |
| Himachal Pradesh | `34/7` | `02041893267054` | 2.50 | Naggar, Kullu, Kullu | Apple |
| Himachal Pradesh | `89/2` | `02082345671093` | 3.00 | Sundernagar, Mandi, Mandi | Wheat |
| Himachal Pradesh | `156/1` | `02063789124057` | 1.50 | Mashobra, Shimla, Shimla | Apple |
| Assam | `67/234` | `18041278936054` | 4.00 | Mariani, Jorhat, Jorhat | Tea |
| Assam | `23/89` | `18082345671093` | 3.50 | Raha, Nagaon, Nagaon | Jute |
| Assam | `112/45` | `18063789124057` | 2.80 | Sarthebari, Barpeta, Barpeta | Paddy |

## Survey Number Formats by State

| State | Format Name | Example | Field in JSON |
|-------|------------|---------|---------------|
| Maharashtra | Gat No. | `12/4A` | `gat` |
| Gujarat | Survey/Block | `45/2` | `survey_block` |
| Karnataka | Sy.No. | `136/2` | `sy_no` |
| Punjab | Khasra | `22//6` | `khasra` |
| Rajasthan | Khasra | `301` | `khasra` |
| Uttar Pradesh | Gata | `512/1` | `gata` |
| Madhya Pradesh | Khasra | `43/3` | `khasra` |
| Tamil Nadu | S.F.No. | `78/1A` | `sf_no` |
| West Bengal | Dag No. | `110/4` | `dag_no` |
| Haryana | Killa No. | `56/7` | `killa_no` |
| Bihar | Khata/Khesra | `45/112` | `khata_khesra` |
| Odisha | Khata/Plot | `78/34` | `khata_plot` |
| Telangana | Sy.No. | `156/2` | `sy_no` |
| Andhra Pradesh | Sy.No. | `123/1` | `sy_no` |
| Kerala | Sy.No./Subdiv | `78/1A-2` | `sy_no_subdiv` |
| Chhattisgarh | Khata/Plot | `34/78` | `khata_plot` |
| Jharkhand | Khata/Plot | `23/45` | `khata_plot` |
| Uttarakhand | Gata | `78/3` | `gata` |
| Himachal Pradesh | Khatauni/Khasra | `34/7` | `khatauni_khasra` |
| Assam | Dag/Patta | `67/234` | `dag_patta` |

## Validation

Run the validation script to check all records:

```bash
cd backend
python scripts/validate_land_records.py
```

Checks: 14-digit ULPIN uniqueness, LGD prefix, India bbox, polygon closure + area scaling, crop allowlist, hierarchy completeness.
