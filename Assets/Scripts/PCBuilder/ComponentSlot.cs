using System;
using UnityEngine;

namespace PCBuilder
{
    // Um encaixe na placa-mãe (ou gabinete) que aceita um tipo específico
    // de componente. Se `requiresLatch` estiver marcado, a peça só encaixa
    // com a trava aberta; ao encaixar, a trava fecha sozinha.
    public class ComponentSlot : MonoBehaviour
    {
        [SerializeField] private ComponentType acceptedType;
        [SerializeField] private bool requiresLatch = true;
        [SerializeField] private LatchController latch;
        [SerializeField] private Transform snapPoint;

        private static readonly Color NeutralTint = Color.white;
        private static readonly Color ValidTint = new Color(0.6f, 1f, 0.6f, 1f);
        private static readonly Color InvalidTint = new Color(1f, 0.55f, 0.55f, 1f);

        public event Action<ComponentSlot> OnFilled;

        public ComponentType AcceptedType => acceptedType;
        public bool IsFilled { get; private set; }
        public Vector3 SnapPosition => snapPoint != null ? snapPoint.position : transform.position;

        private SpriteRenderer sr;

        private void Awake()
        {
            sr = GetComponent<SpriteRenderer>();
        }

        public bool CanAccept(DraggableComponent piece)
        {
            if (piece == null || IsFilled) return false;
            if (piece.Type != acceptedType) return false;
            if (requiresLatch && (latch == null || !latch.IsOpen)) return false;
            return true;
        }

        public void Insert(DraggableComponent piece)
        {
            if (!CanAccept(piece)) return;

            piece.SnapTo(SnapPosition);
            piece.LockInPlace();
            IsFilled = true;
            ClearHighlight();

            if (requiresLatch && latch != null)
            {
                latch.Close();
                latch.SetInteractable(false);
            }

            OnFilled?.Invoke(this);
        }

        // Feedback visual enquanto uma peça está sendo arrastada por cima
        // deste slot: verde se soltar aqui vai encaixar, vermelho se não vai.
        public void HighlightValid()
        {
            if (sr != null) sr.color = ValidTint;
        }

        public void HighlightInvalid()
        {
            if (sr != null) sr.color = InvalidTint;
        }

        public void ClearHighlight()
        {
            if (sr != null) sr.color = NeutralTint;
        }
    }
}
