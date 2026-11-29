# XES profile: BPI_Challenge_2019.xes

- traces (cases): 251,734
- events: 1,595,923
- events per trace: min 1, median 5, max 990
- time range: 1948-01-26T22:59:00.000Z to 2020-04-09T21:59:00.000Z

### Activities

| Activity | Events |
|---|---|
| Record Goods Receipt | 314,097 |
| Create Purchase Order Item | 251,734 |
| Record Invoice Receipt | 228,760 |
| Vendor creates invoice | 219,919 |
| Clear Invoice | 194,393 |
| Record Service Entry Sheet | 164,975 |
| Remove Payment Block | 57,136 |
| Create Purchase Requisition Item | 46,592 |
| Receive Order Confirmation | 32,065 |
| Change Quantity | 21,449 |
| Change Price | 12,423 |
| Delete Purchase Order Item | 8,875 |
| Change Approval for Purchase Order | 7,541 |
| Cancel Invoice Receipt | 7,096 |
| Vendor creates debit memo | 6,255 |
| Change Delivery Indicator | 3,289 |
| Cancel Goods Receipt | 3,096 |
| SRM: In Transfer to Execution Syst. | 1,765 |
| SRM: Created | 1,628 |
| SRM: Complete | 1,628 |
| SRM: Awaiting Approval | 1,628 |
| SRM: Document Completed | 1,628 |
| SRM: Ordered | 1,628 |
| Release Purchase Order | 1,610 |
| SRM: Change was Transmitted | 1,440 |
| Reactivate Purchase Order Item | 543 |
| Block Purchase Order Item | 514 |
| Cancel Subsequent Invoice | 491 |
| Release Purchase Requisition | 467 |
| Change Storage Location | 415 |
| Update Order Confirmation | 244 |
| SRM: Deleted | 188 |
| Record Subsequent Invoice | 167 |
| Set Payment Block | 124 |
| SRM: Transfer Failed (E.Sys.) | 45 |
| Change Currency | 35 |
| Change Final Invoice Indicator | 11 |
| SRM: Transaction Completed | 8 |
| Change payment term | 7 |
| SRM: Incomplete | 6 |
| SRM: Held | 6 |
| Change Rejection Indicator | 2 |

### Case-level attributes

| Attribute | Type | Filled | Distinct values (top) |
|---|---|---|---|
| `Company` | string | 251,734 | companyID_0000 (250,686), companyID_0003 (1,044), companyID_0001 (2), companyID_0002 (2) |
| `Document Type` | string | 251,734 | Standard PO (248,755), Framework order (1,539), EC Purchase order (1,440) |
| `GR-Based Inv. Verif.` | boolean | 251,734 | false (236,552), true (15,182) |
| `Goods Receipt` | boolean | 251,734 | true (250,690), false (1,044) |
| `Item` | string | 251,734 | more than 60 distinct |
| `Item Category` | string | 251,734 | 3-way match, invoice before GR (221,010), 3-way match, invoice after GR (15,182), Consignment (14,498), 2-way match (1,044) |
| `Item Type` | string | 251,734 | Standard (220,186), Consignment (14,498), Service (5,838), Third-party (5,490), Subcontracting (4,678), Limit (1,044) |
| `Name` | string | 251,734 | more than 60 distinct |
| `Purch. Doc. Category name` | string | 251,734 | Purchase order (251,734) |
| `Purchasing Document` | string | 251,734 | more than 60 distinct |
| `Source` | string | 251,734 | sourceSystemID_0000 (251,734) |
| `Spend area text` | string | 251,734 | Packaging (109,199), Sales (65,864), Trading & End Products (22,292), Additives (18,318), CAPEX & SOCS (6,769), Logistics (5,242), Latex & Monomers (5,007),  (3,289), +13 more |
| `Spend classification text` | string | 251,734 | PR (164,717), NPR (81,057),  (3,289), OTHER (2,671) |
| `Sub spend area text` | string | 251,734 | more than 60 distinct |
| `Vendor` | string | 251,734 | more than 60 distinct |
| `concept:name` | string | 251,734 | more than 60 distinct |

### Event-level attributes

| Attribute | Type | Filled | Distinct values (top) |
|---|---|---|---|
| `Cumulative net worth (EUR)` | float | 1,595,923 | more than 60 distinct |
| `User` | string | 1,595,923 | more than 60 distinct |
| `concept:name` | string | 1,595,923 | Record Goods Receipt (314,097), Create Purchase Order Item (251,734), Record Invoice Receipt (228,760), Vendor creates invoice (219,919), Clear Invoice (194,393), Record Service Entry Sheet (164,975), Remove Payment Block (57,136), Create Purchase Requisition Item (46,592), +34 more |
| `org:resource` | string | 1,595,923 | more than 60 distinct |
| `time:timestamp` | date | 1,595,923 | more than 60 distinct |

### Fields that may matter for invoice matching

`Cumulative net worth (EUR)`, `Goods Receipt`, `Vendor`

### First trace (sample)

case attributes: {'Spend area text': 'CAPEX & SOCS', 'Company': 'companyID_0000', 'Document Type': 'EC Purchase order', 'Sub spend area text': 'Facility Management', 'Purchasing Document': '2000000000', 'Purch. Doc. Category name': 'Purchase order', 'Vendor': 'vendorID_0000', 'Item Type': 'Standard', 'Item Category': '3-way match, invoice before GR', 'Spend classification text': 'NPR', 'Source': 'sourceSystemID_0000', 'Name': 'vendor_0000', 'GR-Based Inv. Verif.': 'false', 'Item': '00001', 'concept:name': '2000000000_00001', 'Goods Receipt': 'true'}

- {'User': 'batch_00', 'org:resource': 'batch_00', 'concept:name': 'SRM: Created', 'Cumulative net worth (EUR)': '298.0', 'time:timestamp': '2018-01-02T12:53:00.000Z'}
- {'User': 'batch_00', 'org:resource': 'batch_00', 'concept:name': 'SRM: Complete', 'Cumulative net worth (EUR)': '298.0', 'time:timestamp': '2018-01-02T13:53:00.000Z'}
- {'User': 'batch_00', 'org:resource': 'batch_00', 'concept:name': 'SRM: Awaiting Approval', 'Cumulative net worth (EUR)': '298.0', 'time:timestamp': '2018-01-02T13:53:00.000Z'}
- {'User': 'batch_00', 'org:resource': 'batch_00', 'concept:name': 'SRM: Document Completed', 'Cumulative net worth (EUR)': '298.0', 'time:timestamp': '2018-01-02T13:53:00.000Z'}
- {'User': 'batch_00', 'org:resource': 'batch_00', 'concept:name': 'SRM: In Transfer to Execution Syst.', 'Cumulative net worth (EUR)': '298.0', 'time:timestamp': '2018-01-02T13:53:00.000Z'}
- {'User': 'batch_00', 'org:resource': 'batch_00', 'concept:name': 'SRM: Ordered', 'Cumulative net worth (EUR)': '298.0', 'time:timestamp': '2018-01-02T13:53:00.000Z'}
- {'User': 'batch_00', 'org:resource': 'batch_00', 'concept:name': 'SRM: Change was Transmitted', 'Cumulative net worth (EUR)': '298.0', 'time:timestamp': '2018-01-02T13:53:00.000Z'}
- {'User': 'user_000', 'org:resource': 'user_000', 'concept:name': 'Create Purchase Order Item', 'Cumulative net worth (EUR)': '298.0', 'time:timestamp': '2018-01-02T13:53:00.000Z'}
- {'User': 'NONE', 'org:resource': 'NONE', 'concept:name': 'Vendor creates invoice', 'Cumulative net worth (EUR)': '298.0', 'time:timestamp': '2018-01-02T22:59:00.000Z'}
- {'User': 'user_000', 'org:resource': 'user_000', 'concept:name': 'Record Goods Receipt', 'Cumulative net worth (EUR)': '298.0', 'time:timestamp': '2018-03-06T06:44:00.000Z'}
- {'User': 'user_001', 'org:resource': 'user_001', 'concept:name': 'Record Invoice Receipt', 'Cumulative net worth (EUR)': '298.0', 'time:timestamp': '2018-03-06T07:53:00.000Z'}
- {'User': 'user_002', 'org:resource': 'user_002', 'concept:name': 'Clear Invoice', 'Cumulative net worth (EUR)': '298.0', 'time:timestamp': '2018-03-29T13:06:00.000Z'}
