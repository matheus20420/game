using System.Collections;
using UnityEngine;

namespace PCBuilder
{
    // Peça que o jogador arrasta com o mouse (ex: pente de RAM). Ao soltar,
    // procura um ComponentSlot sob o cursor; se aceitar, encaixa e trava.
    // Caso contrário, volta animado para a posição de origem (bandeja).
    [RequireComponent(typeof(Collider2D))]
    public class DraggableComponent : MonoBehaviour
    {
        [SerializeField] private ComponentType type;
        [SerializeField] private float returnDuration = 0.2f;
        [SerializeField] private LayerMask slotLayerMask = ~0;

        public ComponentType Type => type;
        public bool IsLocked { get; private set; }

        private Camera cam;
        private SpriteRenderer sr;
        private Vector3 startPosition;
        private Vector3 dragOffset;
        private int originalSortingOrder;
        private bool isDragging;
        private Coroutine returnRoutine;
        private Coroutine popRoutine;
        private ComponentSlot hoveredSlot;

        private const int DraggingSortingOrder = 100;

        private void Awake()
        {
            cam = Camera.main;
            sr = GetComponent<SpriteRenderer>();
            startPosition = transform.position;
            if (sr != null) originalSortingOrder = sr.sortingOrder;
        }

        private void OnMouseDown()
        {
            if (IsLocked) return;

            isDragging = true;
            if (returnRoutine != null) StopCoroutine(returnRoutine);

            dragOffset = transform.position - GetMouseWorldPosition();
            if (sr != null) sr.sortingOrder = DraggingSortingOrder;
        }

        private void OnMouseDrag()
        {
            if (!isDragging) return;
            transform.position = GetMouseWorldPosition() + dragOffset;
            UpdateHover();
        }

        private void OnMouseUp()
        {
            if (!isDragging) return;
            isDragging = false;
            ClearHover();

            ComponentSlot slot = FindSlotUnderCursor();
            if (slot != null && slot.CanAccept(this))
            {
                slot.Insert(this);
                PlayInsertPop();
            }
            else
            {
                ReturnToStart();
            }
        }

        private void UpdateHover()
        {
            ComponentSlot slot = FindSlotUnderCursor();
            if (slot == hoveredSlot) return;

            if (hoveredSlot != null) hoveredSlot.ClearHighlight();
            hoveredSlot = slot;
            if (hoveredSlot == null) return;

            if (hoveredSlot.CanAccept(this)) hoveredSlot.HighlightValid();
            else hoveredSlot.HighlightInvalid();
        }

        private void ClearHover()
        {
            if (hoveredSlot != null) hoveredSlot.ClearHighlight();
            hoveredSlot = null;
        }

        private ComponentSlot FindSlotUnderCursor()
        {
            Vector2 point = GetMouseWorldPosition();
            // OverlapPointAll (não OverlapPoint) porque a própria peça sendo
            // arrastada também está sobreposta ao ponto no instante do drop;
            // um único resultado pode devolver o colisor errado.
            Collider2D[] hits = Physics2D.OverlapPointAll(point, slotLayerMask);
            foreach (var hit in hits)
            {
                ComponentSlot slot = hit.GetComponent<ComponentSlot>();
                if (slot != null) return slot;
            }
            return null;
        }

        private Vector3 GetMouseWorldPosition()
        {
            Vector3 mouse = Input.mousePosition;
            mouse.z = cam.WorldToScreenPoint(transform.position).z;
            return cam.ScreenToWorldPoint(mouse);
        }

        public void SnapTo(Vector3 position)
        {
            transform.position = position;
        }

        public void LockInPlace()
        {
            IsLocked = true;
            if (sr != null) sr.sortingOrder = originalSortingOrder;
        }

        private void ReturnToStart()
        {
            if (sr != null) sr.sortingOrder = originalSortingOrder;
            if (returnRoutine != null) StopCoroutine(returnRoutine);
            returnRoutine = StartCoroutine(AnimateReturn());
        }

        private IEnumerator AnimateReturn()
        {
            Vector3 from = transform.position;
            float t = 0f;
            while (t < returnDuration)
            {
                t += Time.deltaTime;
                transform.position = Vector3.Lerp(from, startPosition, t / returnDuration);
                yield return null;
            }
            transform.position = startPosition;
        }

        private void PlayInsertPop()
        {
            if (popRoutine != null) StopCoroutine(popRoutine);
            popRoutine = StartCoroutine(AnimatePop());
        }

        private IEnumerator AnimatePop()
        {
            const float duration = 0.14f;
            Vector3 baseScale = transform.localScale;
            Vector3 peakScale = baseScale * 1.18f;

            float t = 0f;
            while (t < duration)
            {
                t += Time.deltaTime;
                float half = duration * 0.5f;
                float scaleT = t < half ? t / half : 1f - (t - half) / half;
                transform.localScale = Vector3.Lerp(baseScale, peakScale, scaleT);
                yield return null;
            }
            transform.localScale = baseScale;
        }
    }
}
