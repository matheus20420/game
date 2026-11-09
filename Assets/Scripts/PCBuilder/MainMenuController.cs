using UnityEngine;
using UnityEngine.SceneManagement;

namespace PCBuilder
{
    // Liga os botões da tela de início: começar um jogo novo carrega a
    // cena de montagem; sair encerra a aplicação (ou o Play Mode no editor).
    public class MainMenuController : MonoBehaviour
    {
        [SerializeField] private string gameSceneName = "Bancada";

        public void StartNewGame()
        {
            SceneManager.LoadScene(gameSceneName);
        }

        public void QuitGame()
        {
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }
    }
}
