-- One-time execution of the 44 exact duplicate fixture IDs approved by the user.
-- Run only after migration 019 is installed on Neon branch rebuild-schema-dev.
-- The function locks and revalidates each pair, snapshots every duplicate row,
-- rehomes evidence-bearing records, then deletes the redundant fixture shell.
DO $phase1$
DECLARE
    r record;
BEGIN
    FOR r IN
        SELECT * FROM (VALUES
        ('3eb26d34-f7ec-46ef-b080-24380996bb0f'::uuid,'540af5fa-765c-40ee-9061-b207fed3998e'::uuid,'Dundee FC vs Hibernian'),
        ('230c4531-17e1-4f0e-86b8-e711d1e1b330'::uuid,'e6d69c98-3ebd-43fe-a62e-14c5266c1d92'::uuid,'Livingston vs Falkirk'),
        ('90b50c03-387e-4b8a-b095-5dd98ea7fe38'::uuid,'d1caf6e3-cc90-41a5-9d93-5ff6a94a5530'::uuid,'Livingston vs Hearts'),
        ('27c38a39-7538-4499-b5a9-76acf64915b7'::uuid,'e3c8c7aa-be63-4870-a7a5-59478dc97658'::uuid,'Aberdeen vs Livingston'),
        ('ad534d70-a871-48d3-afbe-3fa93fac4a92'::uuid,'ae7337aa-5633-4ca9-bf98-ef89bb1e0831'::uuid,'Dundee FC vs Livingston'),
        ('1704cea2-fa0f-41fd-960c-7a3afda7692e'::uuid,'2c1323c4-0afd-42ef-ab31-7f192f2f4af4'::uuid,'Celtic vs Hibernian'),
        ('1b2e0381-8fec-432d-aa91-977bc5eb8853'::uuid,'4a6ef4eb-4494-4085-a2ea-8dd6435d2f0a'::uuid,'Hearts vs Falkirk'),
        ('66e4a428-5c2d-449d-8134-fc645b2bddef'::uuid,'edf8c066-d51d-436f-b5a8-81fd15833e22'::uuid,'Falkirk vs Dundee FC'),
        ('362ca2b7-7e98-4b84-ad88-1d67239da4f6'::uuid,'9ef39ae2-349a-476b-a4a4-354d565e0921'::uuid,'Motherwell vs Dundee Utd'),
        ('4a00b7dd-a11e-408b-822b-6771f2c8ea11'::uuid,'5d80b0e0-aaee-4022-8939-2041289253ab'::uuid,'Falkirk vs Kilmarnock'),
        ('115e20cc-8e65-4e5a-943c-692a8254139c'::uuid,'857810af-129d-45c5-b2f9-b310b8de09e1'::uuid,'Hearts vs Dundee FC'),
        ('27958164-8a81-4be1-8947-2061be164558'::uuid,'a5759eda-97b1-49d8-a4e8-9067e40f23aa'::uuid,'St. Mirren vs Dundee Utd'),
        ('1e815185-58ec-45ec-a2f1-b4ddcb0963bd'::uuid,'4782e0b8-ccea-4dac-8e96-84ac9f2a18d1'::uuid,'Rangers vs Hibernian'),
        ('8d639d48-22d7-487c-8642-fedaeefc3815'::uuid,'cf40e24f-d2ac-4c00-834e-52831671cd3a'::uuid,'Hibernian vs Hearts'),
        ('06ce8640-c9f0-4888-ba92-b739b2fe9186'::uuid,'74e9b5ab-4bdf-4afd-9c55-6e3fe4121580'::uuid,'Motherwell vs Celtic'),
        ('3658d1e7-9693-463f-b3d1-4b098646c05f'::uuid,'aa1fa9ef-e5dc-45f1-88e8-9738db890e2b'::uuid,'Livingston vs Kilmarnock'),
        ('7a2473b7-e3bf-4ff8-89e9-2e9cdb187ff7'::uuid,'b42525af-2f7b-4192-a77d-d85cc7b0bb2b'::uuid,'Hibernian vs Motherwell'),
        ('4d5719d9-92c1-47e2-a495-d789dc2df69a'::uuid,'5e08e894-030c-445b-95cd-67a306316dc9'::uuid,'Hearts vs Celtic'),
        ('1962e839-821a-415b-ab93-22dfc2912cdf'::uuid,'3065e46e-a04a-4f2b-8db3-b9da4e8f91c9'::uuid,'St. Mirren vs Dundee FC'),
        ('683b6cf0-69fc-4dd2-9d0c-af959e96ef66'::uuid,'8d300489-dfaf-45bd-a3a2-2c83d34efd09'::uuid,'Hibernian vs Rangers'),
        ('28a243c7-a2a7-41b6-ae18-385e6cf784bc'::uuid,'a596d8c8-3b84-4ebe-8929-8cf846738112'::uuid,'Rangers vs Kilmarnock'),
        ('a8ea8de9-6192-4731-abe8-d5b1713828af'::uuid,'ce40b185-6f4e-4347-ad4d-09521c3b0d23'::uuid,'Kilmarnock vs St. Mirren'),
        ('0edb95ca-6b99-4262-a32e-408415f6e5a7'::uuid,'ea216267-8d18-49f8-87b3-c7a2fca53bd5'::uuid,'Dundee Utd vs Kilmarnock'),
        ('76ced87c-e492-4ce1-ba8c-7fc1c72ffb66'::uuid,'bf31fe2f-64ad-4586-b749-4fa328a2fb78'::uuid,'St. Mirren vs Motherwell'),
        ('5f6c90f9-8c05-49ec-87ba-11932528e2fa'::uuid,'636ef43e-cb94-4a78-b7c2-a8351f817e91'::uuid,'Hearts vs Aberdeen'),
        ('6d3313cd-7482-4522-be8d-1c5647241d11'::uuid,'b99959f8-841e-4d0d-b798-34c10b730e30'::uuid,'Dundee FC vs Motherwell'),
        ('12c09377-a38f-48eb-b22b-c0a4cac42194'::uuid,'81a4c845-a47c-464e-ae6e-4be82f38c12d'::uuid,'Rangers vs Aberdeen'),
        ('66efad7e-0470-47a8-acf7-13179a0716b2'::uuid,'8c6c1b75-b680-4fef-bbec-8c8c82acbbe8'::uuid,'Dundee Utd vs Celtic'),
        ('252fd785-dd8f-495a-916d-bae45a23bae6'::uuid,'f819d08b-3602-4e6a-85c7-828e188a0ef6'::uuid,'Motherwell vs Falkirk'),
        ('e4f3f9ba-60aa-44a9-9286-495338da900f'::uuid,'fd5e2e35-9348-480f-a409-0dc21eae3885'::uuid,'St. Mirren vs Aberdeen'),
        ('d97abb98-69d4-4295-be22-4a365c0704ca'::uuid,'f8fb0877-e239-4043-9602-a8c40d12a334'::uuid,'Dundee FC vs Celtic'),
        ('3389693d-2594-465d-a92a-b4c172ed66e2'::uuid,'7d00d502-f4bf-404e-81d6-3cc25f77c6e3'::uuid,'Celtic vs St. Mirren'),
        ('195786ae-6641-41c6-abb7-a0de890f0aa3'::uuid,'2475c0fa-ba2f-41ba-bf4f-5ae9650acd9a'::uuid,'Aberdeen vs Hibernian'),
        ('53721de2-07e7-4581-950c-61211c950e0b'::uuid,'adf0c323-101c-4f74-a48b-062e0657a6e8'::uuid,'St. Mirren vs Livingston'),
        ('cf200dd0-efcf-43ab-b43b-fb73b275ea65'::uuid,'ddcbd149-54a4-4038-9982-4b371662be8d'::uuid,'Dundee Utd vs Dundee FC'),
        ('314e0e16-c3f5-4f86-a2be-94a41c7f1f94'::uuid,'b7604e6f-8d99-4e08-95d9-78bf7503ea41'::uuid,'Rangers vs Motherwell'),
        ('45b9d356-333f-417b-bbbe-5bc3c63d456b'::uuid,'b6fb753e-5671-4900-8300-8880dcb02157'::uuid,'Kilmarnock vs Dundee Utd'),
        ('4a25be46-78b1-4579-8f32-35c72698d0d3'::uuid,'4e53084a-3d49-4ff7-bfbc-99765f59545f'::uuid,'Dundee FC vs St. Mirren'),
        ('41a1b4a6-0c5d-4b5f-ac06-23eb903fde34'::uuid,'53892f2a-335a-4ff0-b6ab-f0a691770cca'::uuid,'Hearts vs Rangers'),
        ('122d4916-2537-4e1d-9403-da9feee25b6e'::uuid,'4e25ec6d-3d47-4263-92fc-21b344df510f'::uuid,'Falkirk vs Hibernian'),
        ('122d4916-2537-4e1d-9403-da9feee25b6e'::uuid,'8746118c-f177-4641-a135-e9946ce56cfb'::uuid,'Falkirk vs Hibernian'),
        ('5e099b44-3a9c-422a-81e0-a50765cc071f'::uuid,'6a52d0ed-43f5-4e95-b4db-1ba99f73c3dd'::uuid,'Motherwell vs Hearts'),
        ('94a3c18b-9fcc-45c2-b53a-47c9084d6b4b'::uuid,'abe5f390-24d9-4b92-8c4b-480eefc06614'::uuid,'Falkirk vs Rangers'),
        ('94a3c18b-9fcc-45c2-b53a-47c9084d6b4b'::uuid,'d999b692-ca1e-476a-a9c1-ba36438c98e7'::uuid,'Falkirk vs Rangers')
        ) AS approved(survivor_id,duplicate_id,match_label)
    LOOP
        PERFORM openfooty.reconcile_duplicate_fixture(
            r.survivor_id,
            r.duplicate_id,
            r.match_label,
            'approved-phase1-duplicate-fixture-reconciliation',
            'User explicitly approved the exact survivor and duplicate IDs in diagnostics/phase1_duplicate_fixture_review_2026-12-21.md. Preserve duplicate results, schedule observations, evidence and external IDs under the survivor; mark duplicate results superseded; remove only the duplicate fixture shell.'
        );
    END LOOP;
END
$phase1$;
