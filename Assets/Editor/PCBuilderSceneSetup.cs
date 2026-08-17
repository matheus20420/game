using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using PCBuilder;

namespace PCBuilder.EditorTools
{
    // Gera as sprites de placeholder e monta a cena de teste (Bancada)
    // inteiramente via API do Editor, para que os GUIDs/fileIDs dos
    // assets sejam sempre os que o próprio Unity atribuiu.
    public static class PCBuilderSceneSetup
    {
        private const string SpritesDir = "Assets/Sprites";
        private const string ScenePath = "Assets/Scenes/Bancada.unity";

        [MenuItem("PCBuilder/Rebuild Test Scene")]
        public static void Rebuild()
        {
            if (!Directory.Exists(SpritesDir)) Directory.CreateDirectory(SpritesDir);
            if (!Directory.Exists("Assets/Scenes")) Directory.CreateDirectory("Assets/Scenes");

            Sprite motherboardSprite = CreateSprite("motherboard_bg", 400, 280, PaintMotherboard);
            Sprite socketSprite = CreateSprite("ram_socket", 50, 160, PaintSocket);
            Sprite latchSprite = CreateSprite("latch", 60, 18, PaintLatch);
            Sprite ramSprite = CreateSprite("ram_piece", 42, 150, PaintRamPiece);
            Sprite deskSprite = CreateSprite("desk_bg", 900, 500, PaintDesk);
            Sprite shadowSprite = CreateSprite("motherboard_shadow", 440, 310, PaintShadow);

            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            GameObject camGO = new GameObject("Main Camera", typeof(Camera), typeof(AudioListener));
            camGO.tag = "MainCamera";
            camGO.transform.position = new Vector3(1f, 0.2f, -10f);
            Camera cam = camGO.GetComponent<Camera>();
            cam.orthographic = true;
            cam.orthographicSize = 2.5f;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.1f, 0.1f, 0.12f);

            new GameObject("BuildManager", typeof(BuildManager));

            CreateSpriteObject("Desk", deskSprite, new Vector3(1f, 0.2f, 0f), -3);
            CreateSpriteObject("Motherboard_Shadow", shadowSprite, new Vector3(0.15f, -0.15f, 0f), -2);

            GameObject mbGO = CreateSpriteObject("Motherboard", motherboardSprite, Vector3.zero, -1);

            GameObject slotGO = CreateSpriteObject("RAM_Slot", socketSprite, new Vector3(1f, 0.3f, 0f), 0);
            slotGO.transform.SetParent(mbGO.transform, true);
            BoxCollider2D slotCollider = slotGO.AddComponent<BoxCollider2D>();
            slotCollider.isTrigger = true;
            slotCollider.size = new Vector2(0.5f, 1.6f);

            GameObject snapGO = new GameObject("SnapPoint");
            snapGO.transform.SetParent(slotGO.transform, true);
            snapGO.transform.localPosition = Vector3.zero;

            GameObject latchGO = CreateSpriteObject("Latch_Visual", latchSprite, Vector3.zero, 1);
            latchGO.transform.SetParent(slotGO.transform, true);
            latchGO.transform.localPosition = new Vector3(0f, -0.95f, 0f);
            latchGO.AddComponent<BoxCollider2D>().size = new Vector2(0.6f, 0.18f);
            LatchController latchScript = latchGO.AddComponent<LatchController>();

            ComponentSlot slotScript = slotGO.AddComponent<ComponentSlot>();
            SerializedObject slotSO = new SerializedObject(slotScript);
            slotSO.FindProperty("acceptedType").enumValueIndex = (int)ComponentType.RAM;
            slotSO.FindProperty("requiresLatch").boolValue = true;
            slotSO.FindProperty("latch").objectReferenceValue = latchScript;
            slotSO.FindProperty("snapPoint").objectReferenceValue = snapGO.transform;
            slotSO.ApplyModifiedPropertiesWithoutUndo();

            GameObject ramGO = CreateSpriteObject("RAM_Piece", ramSprite, new Vector3(2.6f, 0.3f, 0f), 2);
            ramGO.AddComponent<BoxCollider2D>().size = new Vector2(0.42f, 1.5f);
            DraggableComponent dragScript = ramGO.AddComponent<DraggableComponent>();
            SerializedObject dragSO = new SerializedObject(dragScript);
            dragSO.FindProperty("type").enumValueIndex = (int)ComponentType.RAM;
            dragSO.ApplyModifiedPropertiesWithoutUndo();

            EditorSceneManager.SaveScene(scene, ScenePath);
            Debug.Log("Cena reconstruída em " + ScenePath);
        }

        private static GameObject CreateSpriteObject(string name, Sprite sprite, Vector3 pos, int sortingOrder)
        {
            GameObject go = new GameObject(name, typeof(SpriteRenderer));
            go.transform.position = pos;
            SpriteRenderer sr = go.GetComponent<SpriteRenderer>();
            sr.sprite = sprite;
            sr.sortingOrder = sortingOrder;
            return go;
        }

        private static Sprite CreateSprite(string name, int w, int h, Action<Color32[], int, int> paint)
        {
            string pngPath = $"{SpritesDir}/{name}.png";

            Color32[] colors = new Color32[w * h];
            for (int i = 0; i < colors.Length; i++) colors[i] = new Color32(0, 0, 0, 255);
            paint(colors, w, h);

            Texture2D tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            tex.SetPixels32(colors);
            tex.Apply();
            File.WriteAllBytes(pngPath, tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(tex);

            AssetDatabase.ImportAsset(pngPath, ImportAssetOptions.ForceUpdate);
            TextureImporter importer = (TextureImporter)AssetImporter.GetAtPath(pngPath);
            importer.textureType = TextureImporterType.Sprite;
            importer.spriteImportMode = SpriteImportMode.Single;
            importer.spritePixelsPerUnit = 100;
            importer.filterMode = FilterMode.Point;
            importer.mipmapEnabled = false;
            importer.alphaIsTransparency = true;
            TextureImporterPlatformSettings platSettings = importer.GetDefaultPlatformTextureSettings();
            platSettings.textureCompression = TextureImporterCompression.Uncompressed;
            importer.SetPlatformTextureSettings(platSettings);
            EditorUtility.SetDirty(importer);
            importer.SaveAndReimport();

            return AssetDatabase.LoadAssetAtPath<Sprite>(pngPath);
        }

        // --- utilitarios de pixel (origem Unity: y=0 embaixo) ---

        private static void Px(Color32[] c, int w, int h, int x, int y, Color32 col)
        {
            if (x < 0 || x >= w || y < 0 || y >= h) return;
            c[y * w + x] = col;
        }

        private static void Rect(Color32[] c, int w, int h, int x0, int y0, int x1, int y1, Color32 col)
        {
            for (int y = y0; y < y1; y++)
                for (int x = x0; x < x1; x++)
                    Px(c, w, h, x, y, col);
        }

        private static void HLine(Color32[] c, int w, int h, int x0, int x1, int y, Color32 col)
        {
            for (int x = x0; x < x1; x++) Px(c, w, h, x, y, col);
        }

        private static void VLine(Color32[] c, int w, int h, int x, int y0, int y1, Color32 col)
        {
            for (int y = y0; y < y1; y++) Px(c, w, h, x, y, col);
        }

        private static void Circle(Color32[] c, int w, int h, int cx, int cy, int r, Color32 col)
        {
            for (int y = cy - r; y <= cy + r; y++)
                for (int x = cx - r; x <= cx + r; x++)
                    if ((x - cx) * (x - cx) + (y - cy) * (y - cy) <= r * r)
                        Px(c, w, h, x, y, col);
        }

        private static void Noise(Color32[] c, int w, int h, int x0, int y0, int x1, int y1, Color32 baseCol, int amount, System.Random rnd)
        {
            for (int y = y0; y < y1; y++)
            {
                for (int x = x0; x < x1; x++)
                {
                    int d = rnd.Next(-amount, amount + 1);
                    byte r = (byte)Mathf.Clamp(baseCol.r + d, 0, 255);
                    byte g = (byte)Mathf.Clamp(baseCol.g + d, 0, 255);
                    byte b = (byte)Mathf.Clamp(baseCol.b + d, 0, 255);
                    Px(c, w, h, x, y, new Color32(r, g, b, 255));
                }
            }
        }

        // --- pintores ---

        private static void PaintMotherboard(Color32[] c, int w, int h)
        {
            Color32 board = new Color32(26, 78, 50, 255);
            Rect(c, w, h, 0, 0, w, h, board);
            var rnd = new System.Random(2);
            Noise(c, w, h, 0, 0, w, h, board, 6, rnd);

            Color32 chip = new Color32(22, 22, 26, 255);
            Color32 pin = new Color32(170, 170, 175, 255);
            var rnd2 = new System.Random(22);
            int[,] spots = { { 40, 30 }, { 160, 40 }, { 300, 35 }, { 60, 190 }, { 250, 200 }, { 330, 120 } };
            for (int i = 0; i < spots.GetLength(0); i++)
            {
                int cx = spots[i, 0], cy = spots[i, 1];
                int cw = rnd2.Next(26, 44), ch = rnd2.Next(26, 44);
                Rect(c, w, h, cx, cy, cx + cw, cy + ch, chip);
                Rect(c, w, h, cx + 3, cy + 3, cx + cw - 3, cy + ch - 3, new Color32(34, 34, 40, 255));
                for (int px = cx + 2; px < cx + cw - 2; px += 4)
                {
                    Px(c, w, h, px, cy - 1, pin);
                    Px(c, w, h, px, cy + ch, pin);
                }
                for (int py = cy + 2; py < cy + ch - 2; py += 4)
                {
                    Px(c, w, h, cx - 1, py, pin);
                    Px(c, w, h, cx + cw, py, pin);
                }
            }

            Color32 holeRing = new Color32(150, 150, 150, 255);
            Color32 holeDark = new Color32(8, 8, 8, 255);
            int[,] holes = { { 16, 16 }, { w - 16, 16 }, { 16, h - 16 }, { w - 16, h - 16 } };
            for (int i = 0; i < 4; i++)
            {
                Circle(c, w, h, holes[i, 0], holes[i, 1], 7, holeRing);
                Circle(c, w, h, holes[i, 0], holes[i, 1], 4, holeDark);
            }

            Color32 edge = new Color32(14, 46, 30, 255);
            HLine(c, w, h, 0, w, 0, edge);
            HLine(c, w, h, 0, w, h - 1, edge);
            VLine(c, w, h, 0, 0, h, edge);
            VLine(c, w, h, w - 1, 0, h, edge);
        }

        private static void PaintSocket(Color32[] c, int w, int h)
        {
            Color32 wall = new Color32(52, 52, 60, 255);
            Color32 inner = new Color32(16, 16, 20, 255);
            Rect(c, w, h, 0, 0, w, h, wall);
            Rect(c, w, h, 4, 2, w - 4, h - 2, inner);
            Noise(c, w, h, 4, 2, w - 4, h - 2, inner, 4, new System.Random(3));

            Color32 rail = new Color32(100, 100, 112, 255);
            VLine(c, w, h, 4, 2, h - 2, rail);
            VLine(c, w, h, w - 5, 2, h - 2, rail);

            Color32 gold = new Color32(198, 168, 96, 255);
            Color32 goldDark = new Color32(120, 96, 40, 255);
            for (int y = 4; y < 14; y += 3)
            {
                HLine(c, w, h, 6, w - 6, y, gold);
                HLine(c, w, h, 6, w - 6, y + 1, goldDark);
            }

            Color32 key = new Color32(200, 60, 50, 255);
            Rect(c, w, h, w / 2 - 2, 1, w / 2 + 2, 4, key);
        }

        private static void PaintLatch(Color32[] c, int w, int h)
        {
            Color32 body = new Color32(222, 132, 40, 255);
            Rect(c, w, h, 0, 0, w, h, body);
            Noise(c, w, h, 0, 0, w, h, body, 8, new System.Random(4));

            Color32 highlight = new Color32(255, 190, 110, 255);
            Color32 shadow = new Color32(150, 80, 20, 255);
            HLine(c, w, h, 2, w - 2, h - 2, highlight);
            HLine(c, w, h, 2, w - 2, 1, shadow);
            VLine(c, w, h, 1, 1, h - 1, highlight);
            VLine(c, w, h, w - 2, 1, h - 1, shadow);

            Color32 hinge = new Color32(40, 24, 10, 255);
            Circle(c, w, h, w / 2, h / 2, 3, hinge);
        }

        private static void PaintRamPiece(Color32[] c, int w, int h)
        {
            Color32 board = new Color32(40, 122, 78, 255);
            Rect(c, w, h, 0, 0, w, h, board);
            Noise(c, w, h, 0, 0, w, h, board, 5, new System.Random(5));

            Color32 light = new Color32(70, 160, 110, 255);
            Color32 dark = new Color32(24, 90, 58, 255);
            VLine(c, w, h, 1, 0, h, light);
            VLine(c, w, h, w - 2, 0, h, dark);

            Color32 border = new Color32(14, 50, 34, 255);
            HLine(c, w, h, 0, w, h - 1, border);
            VLine(c, w, h, 0, 0, h, border);
            VLine(c, w, h, w - 1, 0, h, border);

            Rect(c, w, h, 4, h - 26, w - 4, h - 8, new Color32(235, 235, 230, 255));
            var rnd = new System.Random(6);
            Color32[] labelColors = { new Color32(40, 60, 160, 255), new Color32(200, 40, 40, 255), new Color32(30, 30, 30, 255) };
            for (int i = 0; i < 24; i++)
            {
                int lx = rnd.Next(6, w - 6);
                int ly = rnd.Next(h - 24, h - 10);
                Px(c, w, h, lx, ly, labelColors[rnd.Next(labelColors.Length)]);
            }

            Color32 chip = new Color32(18, 18, 22, 255);
            Color32 pin = new Color32(150, 150, 155, 255);
            int chipH = 22;
            for (int cy = 30; cy < h - 34; cy += chipH + 6)
            {
                Rect(c, w, h, 5, cy, w - 5, cy + chipH, chip);
                Rect(c, w, h, 7, cy + 2, w - 7, cy + chipH - 2, new Color32(28, 28, 33, 255));
                for (int px = 6; px < w - 6; px += 3)
                {
                    Px(c, w, h, px, cy - 1, pin);
                    Px(c, w, h, px, cy + chipH, pin);
                }
            }

            int notchY = 12;
            Color32 bgCol = board;
            Rect(c, w, h, w / 2 - 3, notchY, w / 2 + 3, notchY + 4, bgCol);
            HLine(c, w, h, w / 2 - 3, w / 2 + 3, notchY + 4, border);

            Color32 gold = new Color32(206, 176, 100, 255);
            Color32 goldDark = new Color32(140, 112, 55, 255);
            int toothW = 3, gap = 1;
            int x = 3;
            while (x < w - 3)
            {
                if (x < w / 2 - 4 || x > w / 2 + 3)
                {
                    Rect(c, w, h, x, 0, x + toothW, 10, gold);
                    HLine(c, w, h, x, x + toothW, 10, goldDark);
                }
                x += toothW + gap;
            }
        }

        private static void PaintDesk(Color32[] c, int w, int h)
        {
            Color32 wood = new Color32(92, 60, 38, 255);
            var rnd = new System.Random(7);
            for (int y = 0; y < h; y++)
            {
                double grain = Math.Sin(y * 0.05) * 4 + Math.Sin(y * 0.13) * 2;
                for (int x = 0; x < w; x++)
                {
                    double wave = Math.Sin((x + grain * 20) * 0.01) * 3;
                    int shade = (int)(grain + wave) + rnd.Next(-3, 4);
                    byte r = (byte)Mathf.Clamp(wood.r + shade, 0, 255);
                    byte g = (byte)Mathf.Clamp(wood.g + shade, 0, 255);
                    byte b = (byte)Mathf.Clamp(wood.b + (int)(shade * 0.6), 0, 255);
                    Px(c, w, h, x, y, new Color32(r, g, b, 255));
                }
            }

            Color32 seam = new Color32(60, 38, 22, 255);
            for (int sx = 0; sx < w; sx += 150)
            {
                VLine(c, w, h, sx, 0, h, seam);
            }

            float cx = w / 2f, cy = h / 2f;
            float maxd = Mathf.Sqrt(cx * cx + cy * cy);
            for (int y = 0; y < h; y += 2)
            {
                for (int x = 0; x < w; x += 2)
                {
                    float d = Mathf.Sqrt((x - cx) * (x - cx) + (y - cy) * (y - cy)) / maxd;
                    if (d > 0.55f)
                    {
                        int dark = (int)((d - 0.55f) * 90);
                        int idx = y * w + x;
                        Color32 cur = c[idx];
                        c[idx] = new Color32(
                            (byte)Mathf.Max(0, cur.r - dark),
                            (byte)Mathf.Max(0, cur.g - dark),
                            (byte)Mathf.Max(0, cur.b - dark),
                            255);
                    }
                }
            }
        }

        private static void PaintShadow(Color32[] c, int w, int h)
        {
            for (int i = 0; i < c.Length; i++) c[i] = new Color32(0, 0, 0, 0);

            float cx = w / 2f, cy = h / 2f;
            for (int y = 0; y < h; y++)
            {
                for (int x = 0; x < w; x++)
                {
                    float dx = Mathf.Abs(x - cx) / (w / 2f);
                    float dy = Mathf.Abs(y - cy) / (h / 2f);
                    float d = Mathf.Max(dx, dy);
                    int a;
                    if (d < 0.75f) a = 120;
                    else if (d < 1f) a = (int)(120 * (1f - (d - 0.75f) / 0.25f));
                    else a = 0;
                    if (a > 0) Px(c, w, h, x, y, new Color32(0, 0, 0, (byte)a));
                }
            }
        }
    }
}
