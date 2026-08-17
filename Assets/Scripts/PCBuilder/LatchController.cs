using System;
using System.Collections;
using UnityEngine;

namespace PCBuilder
{
    // Trava de um slot (ex: trava da RAM). Começa fechada; o jogador clica
    // para abrir antes de poder encaixar a peça. Fecha sozinha quando a
    // peça é inserida com sucesso, imitando o clique real da trava.
    [RequireComponent(typeof(Collider2D))]
    public class LatchController : MonoBehaviour
    {
        [SerializeField] private float openAngle = 35f;
        [SerializeField] private float animationDuration = 0.15f;
        [SerializeField] private bool startOpen = false;

        public event Action<bool> OnStateChanged;

        public bool IsOpen { get; private set; }

        private bool interactable = true;
        private Quaternion closedRotation;
        private Quaternion openRotation;
        private Coroutine animRoutine;

        private void Awake()
        {
            closedRotation = transform.localRotation;
            openRotation = Quaternion.Euler(0f, 0f, openAngle) * closedRotation;
            IsOpen = startOpen;
            transform.localRotation = IsOpen ? openRotation : closedRotation;
        }

        private void OnMouseDown()
        {
            if (!interactable) return;
            Toggle();
        }

        // Chamado pelo ComponentSlot depois que a peça já está encaixada,
        // pra impedir o jogador de reabrir a trava com o componente preso.
        public void SetInteractable(bool value)
        {
            interactable = value;
        }

        public void Toggle()
        {
            SetOpen(!IsOpen);
        }

        public void Open()
        {
            SetOpen(true);
        }

        public void Close()
        {
            SetOpen(false);
        }

        private void SetOpen(bool open)
        {
            if (IsOpen == open) return;
            IsOpen = open;

            if (animRoutine != null) StopCoroutine(animRoutine);
            animRoutine = StartCoroutine(AnimateTo(open ? openRotation : closedRotation));

            OnStateChanged?.Invoke(IsOpen);
        }

        private IEnumerator AnimateTo(Quaternion target)
        {
            Quaternion start = transform.localRotation;
            float t = 0f;
            while (t < animationDuration)
            {
                t += Time.deltaTime;
                transform.localRotation = Quaternion.Slerp(start, target, t / animationDuration);
                yield return null;
            }
            transform.localRotation = target;
        }
    }
}
