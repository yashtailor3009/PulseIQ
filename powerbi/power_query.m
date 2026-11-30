// =====================================================================
// PulseIQ | Power Query (M) - load the model tables
// ---------------------------------------------------------------------
// HOW TO USE
//   1. Home > Transform data > New Source > Blank Query > Advanced Editor
//   2. Create ONE query per block below (paste the block, rename the query
//      exactly as shown in the "// QUERY NAME:" line).
//   3. Create the parameter first: Manage parameters > New > Text
//      Name = DataFolder, value = full path to the powerbi\data folder,
//      e.g.  C:\Projects\PulseIQ\powerbi\data\
// =====================================================================

// QUERY NAME: dim_state
let
    Source  = Csv.Document(File.Contents(DataFolder & "dim_state.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed   = Table.TransformColumnTypes(Headers, {{"state_id", Int64.Type}, {"state", type text}, {"country", type text},
                {"region", type text}, {"is_ut", Int64.Type}, {"latitude", type number}, {"longitude", type number}})
in
    Typed

// QUERY NAME: dim_period
let
    Source  = Csv.Document(File.Contents(DataFolder & "dim_period.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed   = Table.TransformColumnTypes(Headers, {{"period_id", Int64.Type}, {"year", Int64.Type}, {"quarter", Int64.Type},
                {"period_label", type text}, {"quarter_end_date", type date}, {"period_index", Int64.Type}}),
    // Text version of the quarter, handy for slicers (Q1..Q4)
    AddQ    = Table.AddColumn(Typed, "quarter_label", each "Q" & Text.From([quarter]), type text)
in
    AddQ

// QUERY NAME: fact_state_quarter
let
    Source  = Csv.Document(File.Contents(DataFolder & "fact_state_quarter.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed   = Table.TransformColumnTypes(Headers, {{"state", type text}, {"period_id", Int64.Type}, {"txn_count", Int64.Type},
                {"txn_amount", type number}, {"registered_users", Int64.Type}})
in
    Typed

// QUERY NAME: fact_trans_type
let
    Source  = Csv.Document(File.Contents(DataFolder & "fact_trans_type.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed   = Table.TransformColumnTypes(Headers, {{"state", type text}, {"period_id", Int64.Type}, {"trans_type", type text},
                {"txn_count", Int64.Type}, {"txn_amount", type number}})
in
    Typed

// QUERY NAME: fact_brand
let
    Source  = Csv.Document(File.Contents(DataFolder & "fact_brand.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed   = Table.TransformColumnTypes(Headers, {{"state", type text}, {"period_id", Int64.Type}, {"brand", type text},
                {"user_count", Int64.Type}, {"brand_share", type number}})
in
    Typed

// QUERY NAME: fact_district
let
    Source  = Csv.Document(File.Contents(DataFolder & "fact_district.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed   = Table.TransformColumnTypes(Headers, {{"state", type text}, {"district", type text}, {"period_id", Int64.Type},
                {"txn_count", Int64.Type}, {"txn_amount", type number}, {"registered_users", Int64.Type}, {"is_flagged", Int64.Type}}),
    // key used by the district slicer / map (district names repeat across states)
    AddKey  = Table.AddColumn(Typed, "state_district", each [district] & ", " & [state], type text)
in
    AddKey

// QUERY NAME: fact_top_districts
let
    Source  = Csv.Document(File.Contents(DataFolder & "fact_top_districts.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed   = Table.TransformColumnTypes(Headers, {{"state", type text}, {"district", type text}, {"period_id", Int64.Type},
                {"txn_count", Int64.Type}, {"txn_amount", type number}, {"registered_users", Int64.Type}})
in
    Typed

// ---------------------------------------------------------------------
// DISCONNECTED "SELECTOR" TABLES  (these power dropdowns that change how a
// measure behaves - the Power BI equivalent of the Streamlit sidebar)
// ---------------------------------------------------------------------
// QUERY NAME: Metric Selector
let
    Source = #table(type table [Metric = text, Sort = Int64.Type],
        {{"Transaction Value", 1}, {"Transaction Count", 2}, {"Registered Users", 3}, {"Avg Ticket Size", 4}, {"Txns per User (per qtr)", 5}})
in
    Source

// QUERY NAME: Data View
let
    Source = #table(type table [View = text, Sort = Int64.Type], {{"Raw data", 1}, {"Adjusted (excl. flagged districts)", 2}})
in
    Source

// QUERY NAME: Growth Basis
let
    Source = #table(type table [Basis = text, Sort = Int64.Type], {{"YoY", 1}, {"QoQ", 2}})
in
    Source
