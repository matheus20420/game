using System;
using System.Linq;
using UnityEngine;

namespace PCBuilder
{
    // Acompanha todos os slots da montagem atual e avisa quando o PC
    // está completo. Encontra os slots automaticamente na cena.
    public class BuildManager : MonoBehaviour
    {
        public static BuildManager Instance { get; private set; }

        public event Action OnBuildComplete;

        private ComponentSlot[] slots;

        private void Awake()
        {
            Instance = this;
            slots = FindObjectsOfType<ComponentSlot>();
            foreach (var slot in slots)
            {
                slot.OnFilled += HandleSlotFilled;
            }
        }

        private void HandleSlotFilled(ComponentSlot slot)
        {
            Debug.Log($"Componente encaixado: {slot.AcceptedType}");

            if (slots.All(s => s.IsFilled))
            {
                Debug.Log("Montagem completa!");
                OnBuildComplete?.Invoke();
            }
        }
    }
}
