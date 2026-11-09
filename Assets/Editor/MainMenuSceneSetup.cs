using System.Collections.Generic;
using System.IO;
using PCBuilder;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.EventSystems;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace PCBuilder.EditorTools
{
    // Monta a tela de início (menu principal) via API do Editor, no mesmo
    // espírito do PCBuilderSceneSetup: gera a cena do zero pra garantir
    // GUIDs/fileIDs consistentes, e registra as cenas no Build Settings
    // pra que o SceneManager.LoadScene funcione tanto no editor quanto no build.
    public static class MainMenuSceneSetup
    {
        private const string ScenePath = "Assets/Scenes/MainMenu.unity";
        private const string GameScenePath = "Assets/Scenes/Bancada.unity";
        private const string GameSceneName = "Bancada";

        [MenuItem("PCBuilder/Rebuild Main Menu Scene")]
        public static void Rebuild()
        {
            if (!Directory.Exists("Assets/Scenes")) Directory.CreateDirectory("Assets/Scenes");

            Font legacyFont = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            Sprite buttonSprite = AssetDatabase.GetBuiltinExtraResource<Sprite>("UI/Skin/UISprite.psd");

            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            new GameObject("EventSystem", typeof(EventSystem), typeof(StandaloneInputModule));

            GameObject camGO = new GameObject("Main Camera", typeof(Camera), typeof(AudioListener));
            camGO.tag = "MainCamera";
            Camera cam = camGO.GetComponent<Camera>();
            cam.orthographic = true;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.05f, 0.07f, 0.06f);

            GameObject canvasGO = new GameObject("Canvas", typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            Canvas canvas = canvasGO.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            CanvasScaler scaler = canvasGO.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1280, 720);
            scaler.matchWidthOrHeight = 0.5f;

            GameObject controllerGO = new GameObject("MainMenuController", typeof(MainMenuController));
            MainMenuController controller = controllerGO.GetComponent<MainMenuController>();
            SerializedObject controllerSO = new SerializedObject(controller);
            controllerSO.FindProperty("gameSceneName").stringValue = GameSceneName;
            controllerSO.ApplyModifiedPropertiesWithoutUndo();

            GameObject bgGO = CreateUIObject("Background", canvasGO.transform);
            Image bg = bgGO.AddComponent<Image>();
            bg.color = new Color(0.08f, 0.1f, 0.09f, 1f);
            StretchFull(bgGO.GetComponent<RectTransform>());

            GameObject titleGO = CreateUIObject("Title", canvasGO.transform);
            Text title = titleGO.AddComponent<Text>();
            title.font = legacyFont;
            title.text = "PC BUILDER";
            title.fontSize = 72;
            title.fontStyle = FontStyle.Bold;
            title.alignment = TextAnchor.MiddleCenter;
            title.color = new Color(0.78f, 0.95f, 0.8f, 1f);
            RectTransform titleRT = titleGO.GetComponent<RectTransform>();
            titleRT.anchorMin = new Vector2(0.5f, 1f);
            titleRT.anchorMax = new Vector2(0.5f, 1f);
            titleRT.pivot = new Vector2(0.5f, 1f);
            titleRT.sizeDelta = new Vector2(900, 110);
            titleRT.anchoredPosition = new Vector2(0, -90);

            GameObject subGO = CreateUIObject("Subtitle", canvasGO.transform);
            Text sub = subGO.AddComponent<Text>();
            sub.font = legacyFont;
            sub.text = "monte seu computador, peça por peça";
            sub.fontSize = 26;
            sub.alignment = TextAnchor.MiddleCenter;
            sub.color = new Color(0.75f, 0.78f, 0.76f, 1f);
            RectTransform subRT = subGO.GetComponent<RectTransform>();
            subRT.anchorMin = new Vector2(0.5f, 1f);
            subRT.anchorMax = new Vector2(0.5f, 1f);
            subRT.pivot = new Vector2(0.5f, 1f);
            subRT.sizeDelta = new Vector2(700, 50);
            subRT.anchoredPosition = new Vector2(0, -190);

            CreateMenuButton(
                "NewGameButton", "NOVO JOGO", canvasGO.transform, legacyFont, buttonSprite,
                new Vector2(0, 20), new UnityAction(controller.StartNewGame));

            CreateMenuButton(
                "QuitButton", "SAIR", canvasGO.transform, legacyFont, buttonSprite,
                new Vector2(0, -70), new UnityAction(controller.QuitGame));

            EditorSceneManager.SaveScene(scene, ScenePath);
            RegisterBuildScenes();
            Debug.Log("Menu principal reconstruído em " + ScenePath);
        }

        private static GameObject CreateUIObject(string name, Transform parent)
        {
            GameObject go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            return go;
        }

        private static void StretchFull(RectTransform rt)
        {
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
        }

        private static void CreateMenuButton(
            string name, string label, Transform parent, Font font, Sprite buttonSprite,
            Vector2 anchoredPos, UnityAction onClick)
        {
            GameObject btnGO = CreateUIObject(name, parent);
            RectTransform btnRT = btnGO.GetComponent<RectTransform>();
            btnRT.anchorMin = new Vector2(0.5f, 0.5f);
            btnRT.anchorMax = new Vector2(0.5f, 0.5f);
            btnRT.pivot = new Vector2(0.5f, 0.5f);
            btnRT.sizeDelta = new Vector2(320, 64);
            btnRT.anchoredPosition = anchoredPos;

            Image img = btnGO.AddComponent<Image>();
            img.sprite = buttonSprite;
            img.type = Image.Type.Sliced;
            img.color = new Color(0.85f, 0.9f, 0.86f, 1f);

            Button button = btnGO.AddComponent<Button>();
            button.targetGraphic = img;

            GameObject labelGO = CreateUIObject("Label", btnGO.transform);
            StretchFull(labelGO.GetComponent<RectTransform>());
            Text text = labelGO.AddComponent<Text>();
            text.font = font;
            text.text = label;
            text.fontSize = 28;
            text.fontStyle = FontStyle.Bold;
            text.alignment = TextAnchor.MiddleCenter;
            text.color = new Color(0.12f, 0.15f, 0.13f, 1f);

            UnityEventTools.AddPersistentListener(button.onClick, onClick);
            UnityEventTools.SetPersistentListenerState(button.onClick, 0, UnityEventCallState.RuntimeOnly);
        }

        private static void RegisterBuildScenes()
        {
            var scenes = new List<EditorBuildSettingsScene>(EditorBuildSettings.scenes);
            scenes.RemoveAll(s => s.path == ScenePath || s.path == GameScenePath);
            scenes.Insert(0, new EditorBuildSettingsScene(ScenePath, true));
            if (File.Exists(GameScenePath))
            {
                scenes.Insert(1, new EditorBuildSettingsScene(GameScenePath, true));
            }

            EditorBuildSettings.scenes = scenes.ToArray();
        }
    }
}
